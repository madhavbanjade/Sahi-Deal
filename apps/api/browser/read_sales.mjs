// Prints, as JSON, the discounted products a store page shows once its JavaScript has run.
// Usage: node read_sales.mjs <url>. The API worker (sahi_deal.scrapers.platforms.BrowserScraper)
// checks robots.txt before it calls this.
//
// A product is any card holding a link, an image, a crossed-out price and a lower current price:
// that is how almost every store shows a sale, so no per-store code is needed.
import { chromium } from "playwright";

const USER_AGENT =
  "SahiDealBot/0.1 (+https://github.com/madhavbanjade/Sahi-Deal)";

function readCards() {
  const PRICE = /(rs\.?|npr|रु)\s*[\d,]+/i;
  const amount = (text) => {
    const m = (text || "").replace(/,/g, "").match(/\d+(?:\.\d+)?/);
    return m ? parseFloat(m[0]) : null;
  };
  const isStruck = (el) =>
    ["DEL", "S", "STRIKE"].includes(el.tagName) ||
    getComputedStyle(el).textDecorationLine.includes("line-through");
  // On some stores the whole card is the link.
  const linkIn = (el) =>
    el.matches("a[href]") ? el : el.querySelector("a[href]");
  // Query strings are mostly tracking that changes per visit; keep only the ones naming the product.
  const ID_PARAMS = [
    "id",
    "pid",
    "product_id",
    "productid",
    "sku",
    "item",
    "variant",
  ];
  const found = new Map();
  for (const struck of document.querySelectorAll("body *")) {
    const text = struck.textContent.trim();
    if (
      struck.children.length > 2 ||
      !text ||
      text.length > 30 ||
      !/\d/.test(text)
    )
      continue;
    if (!isStruck(struck)) continue;
    const old = amount(text);
    let card = struck.parentElement;
    for (
      let i = 0;
      i < 8 && card && !(linkIn(card) && card.querySelector("img"));
      i++
    ) {
      card = card.parentElement;
    }
    if (!card || !old) continue;
    const link = linkIn(card);
    const img = card.querySelector("img");
    if (!link || !img) continue;
    // A block with several crossed-out prices is a section or a list, not one product card.
    const struckPrices = [...card.querySelectorAll("*")].filter(
      (e) =>
        e.children.length <= 2 &&
        /\d/.test(e.textContent) &&
        isStruck(e) &&
        !isStruck(e.parentElement),
    );
    if (struckPrices.length > 1) continue;
    // Leaf texts that read as a price (or a bare number inside a priced element), below the old one.
    const prices = [...card.querySelectorAll("*")]
      .filter(
        (e) =>
          e.children.length === 0 &&
          e !== struck &&
          !struck.contains(e) &&
          !e.contains(struck),
      )
      .filter(
        (e) =>
          !e.textContent.includes("%") &&
          (PRICE.test(e.textContent) ||
            PRICE.test(e.parentElement?.textContent)),
      )
      .map((e) => amount(e.textContent))
      .filter((n) => n && n < old && n > old * 0.1);
    if (!prices.length) continue;
    const title = card.querySelector(
      "h1,h2,h3,h4,h5,h6,[class*=title],[class*=name]",
    );
    // No title element: the longest text in the card that is not a price, a badge or a button.
    const longest = [...card.querySelectorAll("*")]
      .filter((e) => e.children.length === 0)
      .map((e) => e.textContent.replace(/\s+/g, " ").trim())
      .filter((t) => /\p{L}{3}/u.test(t) && !PRICE.test(t) && !t.includes("%"))
      .sort((a, b) => b.length - a.length)[0];
    const name = (title?.textContent || longest || img.alt || "")
      .replace(/\s+/g, " ")
      .trim();
    const url = new URL(link.href, location.href);
    url.hash = "";
    for (const key of [...url.searchParams.keys()]) {
      if (!ID_PARAMS.includes(key.toLowerCase())) url.searchParams.delete(key);
    }
    // Lazy-loading stores keep the real photo in a data attribute until it scrolls into view.
    let src =
      img.dataset.src ||
      img.dataset.lazySrc ||
      img.dataset.original ||
      img.currentSrc ||
      img.src ||
      "";
    // Image proxies (Next.js /_next/image and the like) carry the original photo in `url`.
    const proxied = URL.canParse(src)
      ? new URL(src).searchParams.get("url")
      : null;
    if (proxied?.startsWith("http")) src = proxied;
    if (!name || found.has(url.href)) continue;
    found.set(url.href, {
      name,
      url: url.href,
      image: src.startsWith("http") ? src : null,
      price: Math.max(...prices),
      original: old,
    });
  }
  return [...found.values()];
}

const url = process.argv[2];
if (!url) {
  console.error("usage: node read_sales.mjs <url>");
  process.exit(2);
}
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ userAgent: USER_AGENT });
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45_000 });
  await page.waitForTimeout(4_000);
  // Many stores load more cards as the visitor scrolls.
  for (let i = 0; i < 4; i++) {
    await page.mouse.wheel(0, 3_000);
    await page.waitForTimeout(800);
  }
  process.stdout.write(JSON.stringify(await page.evaluate(readCards)));
} finally {
  await browser.close();
}
