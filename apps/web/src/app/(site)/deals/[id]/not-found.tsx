import Link from "next/link";

export default function DealNotFound() {
  return (
    <div className="mx-auto flex max-w-content flex-col items-start gap-4 px-4 py-24 sm:px-8">
      <h1 className="m-0 font-display text-[clamp(32px,3.4vw,44px)]/[1.08] font-medium">
        This offer has ended
      </h1>
      <p className="m-0 max-w-[48ch] leading-[1.6] text-muted">
        The shop took it down, or it was never listed. Prices change often, so
        take a look at what is on sale now.
      </p>
      <Link
        href="/deals"
        className="btn gobtn inline-flex min-h-12 items-center rounded-xl bg-green px-6 font-display text-base font-semibold text-white no-underline"
      >
        See all deals
      </Link>
    </div>
  );
}
