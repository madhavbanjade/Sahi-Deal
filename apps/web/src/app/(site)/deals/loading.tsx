const block = "rounded-2xl bg-stone motion-safe:animate-pulse";
const onForest = "rounded-2xl bg-forest-2 motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading offers">
      <div className="bg-forest">
        <div className="mx-auto grid max-w-content items-center gap-x-16 gap-y-8 px-4 pt-14 pb-12 sm:px-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:px-16">
          <div className="flex flex-col gap-4">
            <div className={`${onForest} h-4 w-32`} />
            <div className={`${onForest} h-20 w-80 max-w-full`} />
            <div className={`${onForest} h-14 w-full max-w-[600px]`} />
          </div>
          <div className={`${onForest} h-64`} />
        </div>
        <div className="h-[76px] border-t border-forest-rule" />
      </div>
      <div className="mx-auto flex max-w-content flex-wrap gap-x-12 gap-y-8 px-4 pt-10 pb-20 sm:px-8 lg:px-16">
        <div className={`${block} h-96 max-w-[260px] flex-[1_1_240px]`} />
        <ul className="m-0 grid min-w-0 flex-[999_1_600px] list-none grid-cols-[repeat(auto-fill,minmax(min(100%,230px),1fr))] gap-5 p-0">
          {Array.from({ length: 6 }, (_, i) => (
            <li key={i} className={`${block} h-96`} />
          ))}
        </ul>
      </div>
    </div>
  );
}
