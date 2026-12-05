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
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-brand focus:px-4 focus:py-2 focus:text-body focus:font-medium focus:text-brand-foreground focus:outline-2 focus:outline-offset-2 focus:outline-ring"
      >
        Skip to content
      </a>
      {header}
      <main
        id="main"
        tabIndex={-1}
        className="flex flex-1 flex-col outline-none"
      >
        {children}
      </main>
      {footer}
    </div>
  );
}
