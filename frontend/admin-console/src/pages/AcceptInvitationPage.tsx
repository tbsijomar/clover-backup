/**
 * Accept Invitation Page
 * Handles user invitation acceptance flow
 */

import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { authApi } from "@/lib/api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Loader2, CheckCircle, XCircle, ArrowRight } from "lucide-react";

export function AcceptInvitationPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get("token");

  const [isProcessing, setIsProcessing] = useState(true);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) {
      setError("Invalid invitation link. No token provided.");
      setIsProcessing(false);
      return;
    }

    acceptInvitation();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const acceptInvitation = async () => {
    if (!token) return;

    try {
      setIsProcessing(true);
      await authApi.acceptInvitation(token);
      setSuccess(true);
      setError("");
    } catch (err: unknown) {
      if (err && typeof err === "object" && "data" in err) {
        const apiError = err as { data: { detail: string } };
        setError(apiError.data?.detail || "Failed to accept invitation");
      } else {
        setError("Failed to accept invitation. Please try again or contact your administrator.");
      }
      setSuccess(false);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleProceedToLogin = () => {
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-cyan-50 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="mx-auto mb-4 h-12 w-12 rounded-full bg-indigo-100 flex items-center justify-center">
            {isProcessing ? (
              <Loader2 className="h-6 w-6 text-indigo-600 animate-spin" />
            ) : success ? (
              <CheckCircle className="h-6 w-6 text-green-600" />
            ) : (
              <XCircle className="h-6 w-6 text-red-600" />
            )}
          </div>
          <CardTitle className="text-2xl">
            {isProcessing
              ? "Processing Invitation..."
              : success
              ? "Invitation Accepted!"
              : "Invitation Error"}
          </CardTitle>
          <CardDescription>
            {isProcessing
              ? "Please wait while we process your invitation"
              : success
              ? "Your account has been activated successfully"
              : "There was an issue accepting your invitation"}
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <XCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {success && (
            <>
              <Alert className="border-green-500 bg-green-50 text-green-900">
                <CheckCircle className="h-4 w-4 text-green-600" />
                <AlertDescription>
                  <strong>What's next:</strong>
                  <ul className="mt-2 ml-4 list-disc space-y-1 text-sm">
                    <li>Login with the email and password sent to you</li>
                    <li>You'll be prompted to change your password</li>
                    <li>Set a new secure password for your account</li>
                  </ul>
                </AlertDescription>
              </Alert>

              <Button
                className="w-full"
                onClick={handleProceedToLogin}
                size="lg"
              >
                Proceed to Login
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </>
          )}

          {error && !isProcessing && (
            <div className="text-center">
              <p className="text-sm text-muted-foreground mb-4">
                Need help? Contact your system administrator.
              </p>
              <Button
                variant="outline"
                onClick={() => navigate("/login")}
              >
                Back to Login
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
