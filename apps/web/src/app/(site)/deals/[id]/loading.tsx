const block = "rounded-2xl bg-stone motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading offer"
      className="mx-auto max-w-content px-4 pt-6 pb-24 sm:px-8"
    >
      <div className={`${block} h-4 w-64`} />
      <div className="mt-6 flex flex-wrap gap-x-14 gap-y-10">
        <div className={`${block} min-h-[420px] flex-[1_1_440px]`} />
        <div className="flex flex-[1_1_440px] flex-col justify-center gap-4">
          <div className={`${block} h-5 w-48`} />
          <div className={`${block} h-12 w-full`} />
          <div className={`${block} h-28 w-full`} />
          <div className={`${block} h-14 w-full`} />
        </div>
      </div>
    </div>
  );
}
