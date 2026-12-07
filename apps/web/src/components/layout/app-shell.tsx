type AppShellProps = {
  header: React.ReactNode;
  footer: React.ReactNode;
  children: React.ReactNode;
};

/** Skip link, header, main area and footer. Pages render inside `<main>`. */
export function AppShell({ header, footer, children }: AppShellProps) {
  return (
    <div className="flex min-h-dvh flex-1 flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-mustard focus:px-4 focus:py-2 focus:font-semibold focus:text-mustard-ink"
      >
        Skip to content
      </a>
      {header}
      <main
        id="main"
        tabIndex={-1}
        className="flex-1 outline-none"
      >
        {children}
      </main>
      {footer}
    </div>
  );
}
