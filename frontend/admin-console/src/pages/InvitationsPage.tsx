/**
 * Invitations Management Page
 * Allows admins to view, create, and manage user invitations
 */

import { useEffect, useState } from "react";
import { invitationApi } from "@/lib/api";
import type { UserInvitation, InvitationStatus } from "@/lib/types";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Search,
  UserPlus,
  MoreVertical,
  CheckCircle,
  Clock,
  AlertCircle,
  Ban,
  Mail,
  Copy,
  Trash2,
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { InviteUserDialog } from "@/components/InviteUserDialog";
import { toast } from "sonner";

const getStatusIcon = (status: InvitationStatus) => {
  switch (status) {
    case "pending":
      return <Clock className="h-4 w-4 text-yellow-600" />;
    case "accepted":
      return <CheckCircle className="h-4 w-4 text-green-600" />;
    case "expired":
      return <AlertCircle className="h-4 w-4 text-orange-600" />;
    case "cancelled":
      return <Ban className="h-4 w-4 text-gray-600" />;
  }
};

const getStatusColor = (status: InvitationStatus) => {
  switch (status) {
    case "pending":
      return "bg-yellow-500/10 text-yellow-700 border-yellow-500/20";
    case "accepted":
      return "bg-green-500/10 text-green-700 border-green-500/20";
    case "expired":
      return "bg-orange-500/10 text-orange-700 border-orange-500/20";
    case "cancelled":
      return "bg-gray-500/10 text-gray-700 border-gray-500/20";
  }
};

const getRoleColor = (role: string) => {
  switch (role) {
    case "admin":
      return "bg-purple-500/10 text-purple-700 border-purple-500/20";
    case "developer":
      return "bg-blue-500/10 text-blue-700 border-blue-500/20";
    case "fc":
      return "bg-cyan-500/10 text-cyan-700 border-cyan-500/20";
    default:
      return "bg-gray-500/10 text-gray-700 border-gray-500/20";
  }
};

export function InvitationsPage() {
  const [invitations, setInvitations] = useState<UserInvitation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [page, setPage] = useState(1);
  const [totalInvitations, setTotalInvitations] = useState(0);
  const [inviteDialogOpen, setInviteDialogOpen] = useState(false);
  const [cancelDialogOpen, setCancelDialogOpen] = useState(false);
  const [selectedInvitation, setSelectedInvitation] = useState<UserInvitation | null>(null);
  const pageSize = 20;

  const loadInvitations = async () => {
    try {
      setIsLoading(true);
      const params: { page: number; page_size: number; status_filter?: string } = {
        page,
        page_size: pageSize,
      };

      if (statusFilter !== "all") params.status_filter = statusFilter;

      const response = await invitationApi.list(params);
      setInvitations(response.invitations);
      setTotalInvitations(response.total);
      setError("");
    } catch (err) {
      setError("Failed to load invitations");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadInvitations();
  }, [page, statusFilter]);

  const handleCancelInvitation = async () => {
    if (!selectedInvitation) return;

    try {
      await invitationApi.cancel(selectedInvitation.id);
      toast.success("Invitation cancelled successfully");
      loadInvitations();
      setCancelDialogOpen(false);
      setSelectedInvitation(null);
    } catch (err) {
      toast.error("Failed to cancel invitation");
      console.error(err);
    }
  };

  const handleCopyInvitationLink = (invitation: UserInvitation) => {
    const link = `${window.location.origin}/accept-invitation?token=${invitation.invitation_token}`;
    navigator.clipboard.writeText(link);
    toast.success("Invitation link copied to clipboard");
  };

  const filteredInvitations = invitations.filter((invitation) => {
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      return (
        invitation.invitee_email.toLowerCase().includes(query) ||
        (invitation.invitee_name?.toLowerCase().includes(query) ?? false)
      );
    }
    return true;
  });

  const totalPages = Math.ceil(totalInvitations / pageSize);

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">User Invitations</h1>
          <p className="text-muted-foreground">Manage user invitations and access</p>
        </div>
        <Button onClick={() => setInviteDialogOpen(true)}>
          <UserPlus className="mr-2 h-4 w-4" />
          Invite User
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle>Invitations</CardTitle>
          <CardDescription>View and manage all user invitations</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between mb-6">
            {/* Search */}
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search by email or name..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-9"
              />
            </div>

            {/* Status Filter */}
            <div className="flex gap-2">
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="pending">Pending</SelectItem>
                  <SelectItem value="accepted">Accepted</SelectItem>
                  <SelectItem value="expired">Expired</SelectItem>
                  <SelectItem value="cancelled">Cancelled</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="rounded-md bg-red-50 p-4 mb-4">
              <p className="text-sm text-red-800">{error}</p>
            </div>
          )}

          {/* Table */}
          {isLoading ? (
            <div className="space-y-2">
              {[...Array(5)].map((_, i) => (
                <Skeleton key={i} className="h-12 w-full" />
              ))}
            </div>
          ) : filteredInvitations.length === 0 ? (
            <div className="text-center py-12">
              <Mail className="mx-auto h-12 w-12 text-muted-foreground" />
              <h3 className="mt-4 text-lg font-semibold">No invitations found</h3>
              <p className="text-muted-foreground">
                {searchQuery ? "Try adjusting your search query" : "Start by inviting your first user"}
              </p>
            </div>
          ) : (
            <>
              <div className="rounded-md border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Email</TableHead>
                      <TableHead>Name</TableHead>
                      <TableHead>Role</TableHead>
                      <TableHead>Solution</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Expires</TableHead>
                      <TableHead>Created</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {filteredInvitations.map((invitation) => (
                      <TableRow key={invitation.id}>
                        <TableCell className="font-medium">{invitation.invitee_email}</TableCell>
                        <TableCell>{invitation.invitee_name || "-"}</TableCell>
                        <TableCell>
                          <Badge variant="outline" className={getRoleColor(invitation.role)}>
                            {invitation.role.toUpperCase()}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline" className="bg-blue-500/10 text-blue-700 border-blue-500/20">
                            {invitation.solution_type}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            {getStatusIcon(invitation.status)}
                            <Badge variant="outline" className={getStatusColor(invitation.status)}>
                              {invitation.status}
                            </Badge>
                          </div>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {new Date(invitation.expires_at).toLocaleDateString()}
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {new Date(invitation.created_at).toLocaleDateString()}
                        </TableCell>
                        <TableCell className="text-right">
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="sm">
                                <MoreVertical className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              {invitation.status === "pending" && (
                                <>
                                  <DropdownMenuItem onClick={() => handleCopyInvitationLink(invitation)}>
                                    <Copy className="mr-2 h-4 w-4" />
                                    Copy Link
                                  </DropdownMenuItem>
                                  <DropdownMenuSeparator />
                                  <DropdownMenuItem
                                    onClick={() => {
                                      setSelectedInvitation(invitation);
                                      setCancelDialogOpen(true);
                                    }}
                                    className="text-red-600"
                                  >
                                    <Trash2 className="mr-2 h-4 w-4" />
                                    Cancel
                                  </DropdownMenuItem>
                                </>
                              )}
                              {invitation.status !== "pending" && (
                                <DropdownMenuItem disabled>No actions available</DropdownMenuItem>
                              )}
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="flex items-center justify-between mt-4">
                  <p className="text-sm text-muted-foreground">
                    Showing {(page - 1) * pageSize + 1} to{" "}
                    {Math.min(page * pageSize, totalInvitations)} of {totalInvitations} invitations
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setPage(page - 1)}
                      disabled={page === 1}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setPage(page + 1)}
                      disabled={page >= totalPages}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>

      {/* Invite Dialog */}
      <InviteUserDialog
        open={inviteDialogOpen}
        onOpenChange={setInviteDialogOpen}
        onSuccess={loadInvitations}
      />

      {/* Cancel Confirmation Dialog */}
      <AlertDialog open={cancelDialogOpen} onOpenChange={setCancelDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Cancel Invitation?</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to cancel the invitation for{" "}
              <strong>{selectedInvitation?.invitee_email}</strong>? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel onClick={() => setSelectedInvitation(null)}>
              Cancel
            </AlertDialogCancel>
            <AlertDialogAction onClick={handleCancelInvitation} className="bg-red-600 hover:bg-red-700">
              Yes, Cancel Invitation
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
