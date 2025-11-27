/**
 * Invite User Dialog Component
 * Modal dialog for inviting new users (admin and regular users)
 */

import { useState } from "react";
import { invitationApi } from "@/lib/api";
import { UserRole, SolutionType } from "@/lib/types";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Loader2, Mail, User, Shield, CheckCircle, XCircle, Briefcase } from "lucide-react";

interface InviteUserDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: () => void;
}

export function InviteUserDialog({ open, onOpenChange, onSuccess }: InviteUserDialogProps) {
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<UserRole>(UserRole.FC);
  const [solutionType, setSolutionType] = useState<SolutionType>(SolutionType.SAP_B1);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const resetForm = () => {
    setEmail("");
    setFullName("");
    setRole(UserRole.FC);
    setSolutionType(SolutionType.SAP_B1);
    setError("");
    setSuccess(false);
  };

  const handleClose = () => {
    resetForm();
    onOpenChange(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess(false);
    setIsSubmitting(true);

    try {
      // Validate email
      if (!email || !email.includes("@")) {
        setError("Please enter a valid email address");
        setIsSubmitting(false);
        return;
      }

      // Send invitation
      await invitationApi.create({
        invitee_email: email,
        invitee_name: fullName || undefined,
        role,
        solution_type: solutionType,
      });

      setSuccess(true);
      setIsSubmitting(false);

      // Wait a moment to show success message
      setTimeout(() => {
        handleClose();
        onSuccess?.();
      }, 1500);
    } catch (err: unknown) {
      setIsSubmitting(false);
      if (err && typeof err === "object" && "data" in err) {
        const apiError = err as { data: { detail: string } };
        setError(apiError.data?.detail || "Failed to send invitation");
      } else {
        setError("Failed to send invitation. Please try again.");
      }
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Invite New User</DialogTitle>
          <DialogDescription>
            Send an invitation to a new user. Admin users receive email with login credentials,
            while regular users (FC/Developer) receive Lark bot installation instructions.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit}>
          <div className="space-y-4 py-4">
            {/* Error Message */}
            {error && (
              <Alert variant="destructive">
                <XCircle className="h-4 w-4" />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            {/* Success Message */}
            {success && (
              <Alert className="border-green-500 bg-green-50 text-green-900">
                <CheckCircle className="h-4 w-4 text-green-600" />
                <AlertDescription>Invitation sent successfully!</AlertDescription>
              </Alert>
            )}

            {/* Email Field */}
            <div className="space-y-2">
              <Label htmlFor="email">
                Email Address <span className="text-red-500">*</span>
              </Label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  id="email"
                  type="email"
                  placeholder="user@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="pl-9"
                  required
                  disabled={isSubmitting || success}
                />
              </div>
            </div>

            {/* Full Name Field */}
            <div className="space-y-2">
              <Label htmlFor="fullName">Full Name</Label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  id="fullName"
                  type="text"
                  placeholder="John Doe"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="pl-9"
                  disabled={isSubmitting || success}
                />
              </div>
            </div>

            {/* Role Field */}
            <div className="space-y-2">
              <Label htmlFor="role">
                Role <span className="text-red-500">*</span>
              </Label>
              <Select value={role} onValueChange={(value) => setRole(value as UserRole)} disabled={isSubmitting || success}>
                <SelectTrigger id="role">
                  <div className="flex items-center gap-2">
                    <Shield className="h-4 w-4 text-muted-foreground" />
                    <SelectValue />
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={UserRole.ADMIN}>Admin - Full System Access</SelectItem>
                  <SelectItem value={UserRole.FC}>FC - Functional Consultant</SelectItem>
                  <SelectItem value={UserRole.DEVELOPER}>Developer - Code Access</SelectItem>
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                {role === UserRole.ADMIN
                  ? "Admin users can manage the system and other users"
                  : "Regular users access via Lark bot only"}
              </p>
            </div>

            {/* Solution Type Field */}
            <div className="space-y-2">
              <Label htmlFor="solutionType">
                Solution Type <span className="text-red-500">*</span>
              </Label>
              <Select
                value={solutionType}
                onValueChange={(value) => setSolutionType(value as SolutionType)}
                disabled={isSubmitting || success}
              >
                <SelectTrigger id="solutionType">
                  <div className="flex items-center gap-2">
                    <Briefcase className="h-4 w-4 text-muted-foreground" />
                    <SelectValue />
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={SolutionType.SAP_B1}>SAP B1</SelectItem>
                  <SelectItem value={SolutionType.PN_LOTUS}>PN Lotus</SelectItem>
                  <SelectItem value={SolutionType.PN_V12}>PN V12</SelectItem>
                  <SelectItem value={SolutionType.PN_V10}>PN V10</SelectItem>
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">
                Determines which solution documentation the user can access
              </p>
            </div>

            {/* Info Box - Dynamic based on role */}
            <Alert>
              <AlertDescription className="text-sm">
                <strong>What happens next:</strong>
                {role === UserRole.ADMIN ? (
                  <ul className="mt-2 ml-4 list-disc space-y-1 text-xs">
                    <li>User receives email with frontend URL and temporary password</li>
                    <li>Invitation expires in 7 days</li>
                    <li>Must change password on first login</li>
                  </ul>
                ) : (
                  <ul className="mt-2 ml-4 list-disc space-y-1 text-xs">
                    <li>User receives email with Lark bot installation link</li>
                    <li>Account auto-created when they first message the bot</li>
                    <li>No password required - Lark authentication only</li>
                    <li>Invitation expires in 7 days</li>
                  </ul>
                )}
              </AlertDescription>
            </Alert>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={handleClose}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting || success}>
              {isSubmitting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Sending...
                </>
              ) : success ? (
                <>
                  <CheckCircle className="mr-2 h-4 w-4" />
                  Sent!
                </>
              ) : (
                "Send Invitation"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
