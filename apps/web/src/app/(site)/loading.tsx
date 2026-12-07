const block = "rounded-2xl bg-stone motion-safe:animate-pulse";

/** Home skeleton: the hero band, then the explorer. */
export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading">
      <div className="border-b border-sand bg-cream-2">
        <div className="mx-auto flex max-w-content flex-col items-center gap-5 px-4 py-20 sm:px-8">
          <div className={`${block} h-16 w-full max-w-[640px]`} />
          <div className={`${block} h-6 w-full max-w-[460px]`} />
          <div className={`${block} h-16 w-full max-w-[640px]`} />
        </div>
      </div>
      <div className="mx-auto flex max-w-content flex-col gap-5 px-4 pt-[72px] pb-24 sm:px-8">
        <div className={`${block} h-9 w-72`} />
        <div className={`${block} h-80 w-full`} />
      </div>
    </div>
  );
}
