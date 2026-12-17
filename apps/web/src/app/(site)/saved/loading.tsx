const block = "rounded-2xl bg-stone motion-safe:animate-pulse";
const onForest = "rounded-2xl bg-forest-2 motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading saved offers">
      <div className="bg-forest">
        <div className="mx-auto flex max-w-content flex-col gap-4 px-4 pt-14 pb-10 sm:px-8 lg:px-16">
          <div className={`${onForest} h-4 w-40`} />
          <div className={`${onForest} h-20 w-96 max-w-full`} />
          <div className={`${onForest} h-10 w-80 max-w-full`} />
        </div>
      </div>
      <div className="mx-auto flex max-w-content flex-col gap-4 px-4 pt-6 pb-20 sm:px-8 lg:px-16">
        {Array.from({ length: 3 }, (_, i) => (
          <div key={i} className={`${block} h-28`} />
        ))}
      </div>
    </div>
  );
}
