/**
 * Sidebar navigation component for the admin console
 * Contains navigation links to different sections
 */

import { LayoutDashboard, Users, Activity, Database, Search, MessageSquare } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { cn } from "@/lib/utils";
import { CloverLogo } from "@/components/branding/CloverLogo";

interface NavItem {
  title: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  description?: string;
}

const navItems: NavItem[] = [
  {
    title: "Dashboard",
    href: "/",
    icon: LayoutDashboard,
    description: "System overview and metrics",
  },
  {
    title: "Services",
    href: "/services",
    icon: Activity,
    description: "Service health monitoring",
  },
  {
    title: "Knowledge Base",
    href: "/knowledge-base",
    icon: Database,
    description: "Document management",
  },
  {
    title: "Query Test",
    href: "/query-test",
    icon: Search,
    description: "Test hybrid search",
  },
  {
    title: "Agent Chat",
    href: "/agent-chat",
    icon: MessageSquare,
    description: "Chat with agent",
  },
  {
    title: "Users",
    href: "/users",
    icon: Users,
    description: "User management",
  },
];

export function Sidebar() {
  const location = useLocation();

  return (
    <aside className="fixed left-0 top-16 z-40 h-[calc(100vh-4rem)] w-64 border-r border-border bg-card">
      <div className="flex h-full flex-col gap-2 p-4">
        <nav className="flex-1 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.href;

            return (
              <Link
                key={item.href}
                to={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  "hover:bg-accent hover:text-accent-foreground",
                  isActive
                    ? "bg-primary text-primary-foreground hover:bg-primary/90"
                    : "text-muted-foreground"
                )}
              >
                <Icon className="h-5 w-5" />
                <div className="flex flex-col">
                  <span>{item.title}</span>
                  {item.description && !isActive && (
                    <span className="text-xs text-muted-foreground">
                      {item.description}
                    </span>
                  )}
                </div>
              </Link>
            );
          })}
        </nav>

        {/* Footer - Version Info */}
        <div className="border-t border-border pt-4">
          <div className="flex items-center gap-3 rounded-lg px-3 py-2 text-xs text-muted-foreground">
            <div className="flex h-8 w-8 items-center justify-center rounded-full border border-border bg-card">
              <CloverLogo size="sm" />
            </div>
            <div>
              <p className="font-semibold text-foreground">Clover</p>
              <p>Version 2.1.0</p>
              <p>Admin Console</p>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}

