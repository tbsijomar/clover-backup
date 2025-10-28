/**
 * Footer component for the admin console
 * Contains copyright and branding information
 */

import direcLogo from "@/assets/direc-logo.png";

export function Footer() {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="border-t border-border bg-background">
      <div className="container flex flex-col items-center justify-between gap-4 py-6 md:flex-row md:py-8 px-4">
        {/* Company Info */}
        <div className="flex flex-col items-center gap-2 md:items-start">
          <p className="text-sm text-muted-foreground">
            &copy; {currentYear} Direc Business Technologies Inc.
          </p>
          <p className="text-xs text-muted-foreground">
            All rights reserved.
          </p>
        </div>

        {/* Direc Logo Placeholder */}
        <div className="flex items-center gap-2">
          <div className="flex h-8 items-center justify-center rounded-md px-3">
            <img
              src={direcLogo}
              alt="Direc Logo"
              className="h-5 w-auto object-contain"
            />
          </div>
        </div>
      </div>
    </footer>
  );
}
