const block = "rounded-2xl bg-stone motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading offer"
      className="mx-auto max-w-content px-4 pt-6 pb-24 sm:px-8 lg:px-16"
    >
      <div className={`${block} h-4 w-64`} />
      <div className="mt-6 grid gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)]">
        <div className={`${block} aspect-square rounded-3xl`} />
        <div className="flex flex-col gap-4">
          <div className={`${block} h-5 w-48`} />
          <div className={`${block} h-24 w-full`} />
          <div className={`${block} h-48 w-full rounded-3xl`} />
          <div className={`${block} h-14 w-full`} />
        </div>
      </div>
    </div>
  );
}
