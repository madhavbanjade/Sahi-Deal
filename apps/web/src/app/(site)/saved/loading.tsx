const block = "rounded-[18px] bg-stone motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading saved offers">
      <div className="border-b border-sand bg-cream-2">
        <div className="mx-auto flex max-w-content flex-col gap-4 px-4 pt-9 pb-6 sm:px-8">
          <div className={`${block} h-4 w-40`} />
          <div className={`${block} h-14 w-80`} />
          <div className={`${block} h-10 w-96 max-w-full`} />
        </div>
      </div>
      <div className="mx-auto flex max-w-content flex-col gap-4 px-4 pt-6 pb-20 sm:px-8">
        {Array.from({ length: 3 }, (_, i) => (
          <div key={i} className={`${block} h-28`} />
        ))}
      </div>
    </div>
  );
}
