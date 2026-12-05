/** Footer for the sign-in and sign-up pages. Terms, Privacy and Contact are plain text: no such pages yet. */
export function AuthFooter() {
  return (
    <footer className="border-t border-border bg-surface">
      <div className="flex items-center justify-between px-4 py-5 text-[13px] lg:px-24">
        <p className="font-medium text-foreground">
          sahi deal · Kathmandu Valley
        </p>
        <p className="hidden text-muted-foreground lg:block">
          Terms · Privacy · Contact
        </p>
      </div>
    </footer>
  );
}
