const block = "rounded-2xl bg-stone motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading prices" className="pb-24">
      <div className="border-b border-line">
        <div className="mx-auto grid max-w-content items-center gap-x-16 gap-y-10 px-4 py-14 sm:px-8 lg:min-h-[560px] lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:px-16">
          <div className="flex flex-col gap-5">
            <div className={`${block} h-4 w-40`} />
            <div className={`${block} h-36 w-full max-w-[460px]`} />
            <div className={`${block} h-16 w-full max-w-[560px]`} />
          </div>
          <div className="h-[420px] rounded-[28px] bg-forest motion-safe:animate-pulse" />
        </div>
      </div>
      <div className="mx-auto mt-16 grid max-w-content gap-x-12 gap-y-10 px-4 sm:px-8 lg:grid-cols-[minmax(0,8fr)_minmax(0,4fr)] lg:px-16">
        <div className={`${block} h-96`} />
        <div className={`${block} h-96`} />
      </div>
    </div>
  );
}
