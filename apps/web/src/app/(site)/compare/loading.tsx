const block = "rounded-[18px] bg-stone motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading prices"
      className="mx-auto max-w-content px-4 pt-7 pb-24 sm:px-8"
    >
      <div className={`${block} h-4 w-40`} />
      <div className={`${block} mt-5 h-14 w-72`} />
      <div className={`${block} mt-9 h-56 w-full`} />
      <div className="mt-7 flex flex-wrap gap-7">
        <div className={`${block} h-96 flex-[999_1_600px]`} />
        <div className={`${block} h-96 flex-[1_1_340px]`} />
      </div>
    </div>
  );
}
