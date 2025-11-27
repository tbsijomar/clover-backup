/**
 * Dashboard page showing system overview and service health
 */

import { useEffect, useState } from "react";
import { dashboardApi } from "@/lib/api";
import type { DashboardResponse, ServiceStatus, ServiceHealth } from "@/lib/types";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { Activity, Users, MessageSquare, TestTube, RefreshCw } from "lucide-react";
import { Separator } from "@/components/ui/separator";
import { CloverLogo } from "@/components/branding/CloverLogo";
import { PostgreSQLERDDialog } from "@/components/dashboard/PostgreSQLERDDialog";
import { ChromaDBCollectionsDialog } from "@/components/dashboard/ChromaDBCollectionsDialog";
import { toast } from "sonner";

const getStatusColor = (status: ServiceStatus) => {
  switch (status) {
    case "UP":
      return "bg-green-500/10 text-green-700 border-green-500/20";
    case "DEGRADED":
      return "bg-yellow-500/10 text-yellow-700 border-yellow-500/20";
    case "DOWN":
      return "bg-red-500/10 text-red-700 border-red-500/20";
    default:
      return "bg-gray-500/10 text-gray-700 border-gray-500/20";
  }
};

export function DashboardPage() {
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshingServices, setRefreshingServices] = useState<Set<string>>(new Set());
  const [showPostgreSQLDialog, setShowPostgreSQLDialog] = useState(false);
  const [showChromaDBDialog, setShowChromaDBDialog] = useState(false);

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const data = await dashboardApi.getDashboard();
        setDashboard(data);
      } catch (err) {
        setError("Failed to load dashboard data");
        console.error(err);
      } finally {
        setIsLoading(false);
      }
    };

    loadDashboard();

    // Refresh every 30 seconds
    const interval = setInterval(loadDashboard, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleServiceClick = (serviceName: string) => {
    if (serviceName === "PostgreSQL") {
      setShowPostgreSQLDialog(true);
    } else if (serviceName === "ChromaDB") {
      setShowChromaDBDialog(true);
    }
  };

  const refreshService = async (serviceName: string) => {
    setRefreshingServices((prev) => new Set(prev).add(serviceName));

    try {
      let updatedService: ServiceHealth;

      switch (serviceName) {
        case "Redis":
          updatedService = await dashboardApi.checkRedisHealth();
          break;
        case "PostgreSQL":
          updatedService = await dashboardApi.checkPostgreSQLHealth();
          break;
        case "ChromaDB":
          updatedService = await dashboardApi.checkChromaDBHealth();
          break;
        case "Ingestion Service":
          updatedService = await dashboardApi.checkIngestionServiceHealth();
          break;
        default:
          throw new Error(`Unknown service: ${serviceName}`);
      }

      // Update the service in the dashboard state
      setDashboard((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          services: prev.services.map((s) =>
            s.name === serviceName ? updatedService : s
          ),
        };
      });

      toast.success(`${serviceName} refreshed`);
    } catch (err) {
      console.error(`Failed to refresh ${serviceName}:`, err);
      toast.error(`Failed to refresh ${serviceName}`);
    } finally {
      setRefreshingServices((prev) => {
        const next = new Set(prev);
        next.delete(serviceName);
        return next;
      });
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div>
          <Skeleton className="h-8 w-64 mb-2" />
          <Skeleton className="h-4 w-96" />
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <Skeleton className="h-32" />
          <Skeleton className="h-32" />
          <Skeleton className="h-32" />
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  if (error || !dashboard) {
    return (
      <div className="flex items-center justify-center h-96">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle>Error Loading Dashboard</CardTitle>
            <CardDescription>{error || "Unknown error occurred"}</CardDescription>
          </CardHeader>
        </Card>
      </div>
    );
  }

  const { system_overview, services } = dashboard;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-full border border-border bg-card shadow-sm">
            <CloverLogo size="lg" />
          </div>
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-foreground">Dashboard</h1>
            <p className="text-muted-foreground mt-2">
              System overview and service health monitoring
            </p>
          </div>
        </div>
        <div className="hidden lg:flex items-center gap-2 rounded-full border border-border bg-card px-4 py-2 text-sm text-muted-foreground">
          <span className="font-semibold text-foreground">Clover</span>
          <span>Admin Console</span>
        </div>
      </div>

      {/* System Overview Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {/* Active Users */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Users (24h)</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-foreground">
              {system_overview.active_users_24h}
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              Users active in the last 24 hours
            </p>
          </CardContent>
        </Card>

        {/* Queries Today */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Queries Today</CardTitle>
            <MessageSquare className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-foreground">
              {system_overview.total_queries_24h}
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              Total conversations in 24h
            </p>
          </CardContent>
        </Card>

        {/* Avg Response Time */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Response Time</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-foreground">
              {system_overview.avg_response_time_ms.toFixed(0)}ms
            </div>
            <p className="text-xs text-muted-foreground mt-1">Average query response time</p>
          </CardContent>
        </Card>

        {/* Total Conversations */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Conversations</CardTitle>
            <MessageSquare className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-foreground">
              {system_overview.total_conversations.toLocaleString()}
            </div>
            <p className="text-xs text-muted-foreground mt-1">All-time conversations</p>
          </CardContent>
        </Card>

        {/* Total Test Runs */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Test Runs</CardTitle>
            <TestTube className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-foreground">
              {system_overview.total_test_runs.toLocaleString()}
            </div>
            <p className="text-xs text-muted-foreground mt-1">Playwright tests executed</p>
          </CardContent>
        </Card>

        {/* Total Documents */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Documents</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-foreground">
              {system_overview.total_documents.toLocaleString()}
            </div>
            <p className="text-xs text-muted-foreground mt-1">Documents in knowledge base</p>
          </CardContent>
        </Card>
      </div>

      {/* Service Health */}
      <Card>
        <CardHeader>
          <CardTitle>Service Health</CardTitle>
          <CardDescription>Real-time status of all system services</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {services.map((service, index) => {
              const isClickable = service.name === "PostgreSQL" || service.name === "ChromaDB";

              return (
              <div key={service.name}>
                <div className="flex items-start justify-between gap-4">
                  <div
                    className={`space-y-1 flex-1 ${isClickable ? 'cursor-pointer hover:opacity-80 transition-opacity' : ''}`}
                    onClick={() => isClickable && handleServiceClick(service.name)}
                  >
                    <div className="flex items-center gap-3">
                      <h3 className="font-medium text-foreground">{service.name}</h3>
                      <Badge className={getStatusColor(service.status)}>
                        {service.status}
                      </Badge>
                      {isClickable && (
                        <span className="text-xs text-muted-foreground">(Click to view details)</span>
                      )}
                    </div>

                    {service.message && (
                      <p className="text-sm text-muted-foreground">{service.message}</p>
                    )}

                    {service.last_heartbeat && (
                      <p className="text-xs text-muted-foreground">
                        Last ping: {new Date(service.last_heartbeat).toLocaleTimeString()}
                      </p>
                    )}
                  </div>

                  <div className="flex items-start gap-3">
                    {service.latency_p50_ms && (
                      <div className="text-right">
                        <div className="text-sm font-medium text-foreground">
                          {service.latency_p50_ms.toFixed(0)}ms
                        </div>
                        <div className="text-xs text-muted-foreground">p50 latency</div>
                      </div>
                    )}

                    {/* Manual Refresh Button */}
                    {["Redis", "PostgreSQL", "ChromaDB", "Ingestion Service"].includes(service.name) && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => refreshService(service.name)}
                        disabled={refreshingServices.has(service.name)}
                        className="border-[#37A533] text-[#37A533] hover:bg-[#37A533] hover:text-white"
                      >
                        <RefreshCw
                          className={`h-4 w-4 ${
                            refreshingServices.has(service.name) ? "animate-spin" : ""
                          }`}
                        />
                      </Button>
                    )}
                  </div>
                </div>

                {service.latency_p95_ms && service.latency_p99_ms && (
                  <div className="flex gap-4 mt-2 text-xs text-muted-foreground">
                    <span>p95: {service.latency_p95_ms.toFixed(0)}ms</span>
                    <span>p99: {service.latency_p99_ms.toFixed(0)}ms</span>
                    {service.error_rate !== null && (
                      <span>Error rate: {(service.error_rate * 100).toFixed(2)}%</span>
                    )}
                  </div>
                )}

                {index < services.length - 1 && <Separator className="mt-4" />}
              </div>
            );
            })}
          </div>
        </CardContent>
      </Card>

      {/* PostgreSQL ERD Dialog */}
      <PostgreSQLERDDialog
        open={showPostgreSQLDialog}
        onClose={() => setShowPostgreSQLDialog(false)}
      />

      {/* ChromaDB Collections Dialog */}
      <ChromaDBCollectionsDialog
        open={showChromaDBDialog}
        onClose={() => setShowChromaDBDialog(false)}
      />
    </div>
  );
}

