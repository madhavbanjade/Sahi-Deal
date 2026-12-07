const block = "rounded-[14px] bg-stone motion-safe:animate-pulse";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading offers">
      <div className="border-b border-sand bg-cream-2">
        <div className="mx-auto flex max-w-content flex-col gap-4 px-4 pt-9 pb-10 sm:px-8">
          <div className={`${block} h-4 w-32`} />
          <div className={`${block} h-16 w-72`} />
          <div className={`${block} h-14 w-full max-w-[600px]`} />
        </div>
      </div>
      <div className="mx-auto flex max-w-content flex-wrap gap-8 px-4 pt-8 pb-20 sm:px-8">
        <div className={`${block} h-96 flex-[1_1_240px] max-w-[260px]`} />
        <ul className="m-0 grid min-w-0 flex-[999_1_600px] list-none grid-cols-[repeat(auto-fill,minmax(min(100%,240px),1fr))] gap-5 p-0">
          {Array.from({ length: 6 }, (_, i) => (
            <li key={i} className={`${block} h-80`} />
          ))}
        </ul>
      </div>
    </div>
  );
}
