const block = "rounded-2xl bg-stone motion-safe:animate-pulse";

/** Home skeleton: the search on the left, the price board on the right, then the explorer. */
export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading">
      <div className="border-b border-line">
        <div className="mx-auto grid max-w-content items-center gap-x-16 gap-y-10 px-4 py-12 sm:px-8 lg:min-h-[calc(100dvh-69px)] lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:px-16">
          <div className="flex flex-col gap-5">
            <div className={`${block} h-36 w-full max-w-[460px]`} />
            <div className={`${block} h-7 w-full max-w-[380px]`} />
            <div className={`${block} h-16 w-full max-w-[560px]`} />
          </div>
          <div className="h-[520px] rounded-[28px] bg-forest motion-safe:animate-pulse" />
        </div>
      </div>
      <div className="mx-auto flex max-w-content flex-col gap-5 px-4 py-24 sm:px-8 lg:px-16">
        <div className={`${block} h-14 w-96 max-w-full`} />
        <div className={`${block} h-96 w-full`} />
      </div>
    </div>
  );
}
