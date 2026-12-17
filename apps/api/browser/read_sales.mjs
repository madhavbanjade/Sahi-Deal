// Prints, as JSON, the products a store page shows once its JavaScript has run.
// Usage: node read_sales.mjs <url> [--all]. The API worker (sahi_deal.scrapers.platforms) checks
// robots.txt before it calls this.
//
// Default (a sale page): a product is any card holding a link, an image, a crossed-out price and a
// lower current price, which is how almost every store shows a sale, so no per-store code is
// needed. --all (a search results page): every card with one product link, an image and a price,
// discounted or not; `original` equals `price` when nothing is crossed out.
import { chromium } from "playwright";

const USER_AGENT =
  "SahiDealBot/0.1 (+https://github.com/madhavbanjade/Sahi-Deal)";

function readCards(all) {
  const PRICE = /(rs\.?|npr|रु)\s*[\d,]+/i;
  const amount = (text) => {
    const m = (text || "").replace(/,/g, "").match(/\d+(?:\.\d+)?/);
    return m ? parseFloat(m[0]) : null;
  };
  const isStruck = (el) =>
    ["DEL", "S", "STRIKE"].includes(el.tagName) ||
    getComputedStyle(el).textDecorationLine.includes("line-through");
  const isPrice = (e) =>
    e.children.length === 0 &&
    !e.textContent.includes("%") &&
    (PRICE.test(e.textContent) || PRICE.test(e.parentElement?.textContent));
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
  const cleanUrl = (href) => {
    const url = new URL(href, location.href);
    url.hash = "";
    for (const key of [...url.searchParams.keys()]) {
      if (!ID_PARAMS.includes(key.toLowerCase())) url.searchParams.delete(key);
    }
    return url.href;
  };
  // A crossed-out price: a short numeric element struck through (its parent is not).
  const isStruckPrice = (e) => {
    const t = e.textContent.trim();
    return (
      e.children.length <= 2 &&
      t.length <= 30 &&
      /\d/.test(t) &&
      isStruck(e) &&
      !isStruck(e.parentElement)
    );
  };
  const struckIn = (card) =>
    [...card.querySelectorAll("*")].filter(isStruckPrice);

  const starts = [...document.querySelectorAll("body *")].filter((e) =>
    all ? isPrice(e) && !isStruck(e) : isStruckPrice(e),
  );
  const found = new Map();
  for (const start of starts) {
    let card = start.parentElement;
    for (
      let i = 0;
      i < 8 && card && !(linkIn(card) && card.querySelector("img"));
      i++
    ) {
      card = card.parentElement;
    }
    if (!card) continue;
    const link = linkIn(card);
    const img = card.querySelector("img");
    if (!link || !img) continue;
    // A block with several crossed-out prices, or links to several products, is a section or a
    // list, not one product card.
    const struck = struckIn(card);
    if (struck.length > 1) continue;
    const hrefs = new Set(
      [card, ...card.querySelectorAll("a[href]")]
        .filter((a) => a.matches("a[href]"))
        .map((a) => cleanUrl(a.href)),
    );
    if (all && hrefs.size > 1) continue;
    const old = struck.length ? amount(struck[0].textContent) : null;
    if (!all && !old) continue;
    // Leaf texts that read as a price (or a bare number inside a priced element), below the old one.
    const prices = [...card.querySelectorAll("*")]
      .filter(
        (e) => isPrice(e) && !struck.some((s) => s === e || s.contains(e)),
      )
      .map((e) => amount(e.textContent))
      .filter((n) => n && (!old || (n < old && n > old * 0.1)));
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
    const url = cleanUrl(link.href);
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
    if (!name || found.has(url)) continue;
    const price = Math.max(...prices);
    found.set(url, {
      name,
      url,
      // A stand-in shown until the real photo loads is no photo at all.
      image:
        src.startsWith("http") && !/placeholder|blank|spacer|loading/i.test(src)
          ? src
          : null,
      price,
      original: old ?? price,
    });
  }
  return [...found.values()];
}

const [url, mode] = process.argv.slice(2);
if (!url) {
  console.error("usage: node read_sales.mjs <url> [--all]");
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
  process.stdout.write(
    JSON.stringify(await page.evaluate(readCards, mode === "--all")),
  );
} finally {
  await browser.close();
}
