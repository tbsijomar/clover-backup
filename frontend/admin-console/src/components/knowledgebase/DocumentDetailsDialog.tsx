/**
 * Document Details Dialog Component
 * Shows detailed information about a document and allows delete/rollback
 */

import { useState } from "react";
import { FileText, AlertCircle, Trash2, Loader2 } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import { knowledgeBaseApi } from "@/lib/api";
import { toast } from "sonner";
import type { FileStatus } from "@/lib/types";

interface DocumentDetailsDialogProps {
  document: {
    id: string;
    filename: string;
    format: string;
    status: FileStatus;
    system: string;
    module: string;
    version: string;
    chunks_total: number | null;
    chunks_processed: number | null;
    created_at: string;
    collection: string;
  };
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onDeleted?: () => void;
}

export function DocumentDetailsDialog({
  document,
  open,
  onOpenChange,
  onDeleted,
}: DocumentDetailsDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  const handleDelete = async () => {
    if (!confirm(`Are you sure you want to delete this document and all its chunks from the knowledge base? This action cannot be undone.`)) {
      return;
    }

    setIsDeleting(true);
    try {
      await knowledgeBaseApi.rollbackJob(document.id);
      toast.success("Document deleted successfully");
      onDeleted?.();
    } catch (error) {
      console.error("Failed to delete document:", error);
      toast.error(error instanceof Error ? error.message : "Failed to delete document");
    } finally {
      setIsDeleting(false);
    }
  };

  const getProgress = () => {
    // During processing, chunks_processed represents step number (1-5)
    // After completion, it represents actual chunk count
    if (document.status === "completed") {
      return 100;
    }
    
    if (document.status === "failed" || document.status === "pending") {
      return 0;
    }
    
    // For in-progress documents, calculate based on steps (1-5)
    if (document.chunks_processed && document.chunks_processed <= 5) {
      return Math.round((document.chunks_processed / 5) * 100);
    }
    
    return 0;
  };

  const getStatusColor = () => {
    switch (document.status) {
      case "completed":
        return "text-[#37A533]";
      case "failed":
        return "text-red-600";
      case "pending":
        return "text-gray-500";
      default:
        return "text-blue-600";
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat("en-US", {
      month: "long",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }).format(date);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-[#111613]">
            <FileText className="h-5 w-5" />
            Document Details
          </DialogTitle>
          <DialogDescription>
            View detailed information about this document
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6 py-4">
          {/* Basic Information */}
          <div className="space-y-4">
            <div>
              <h3 className="text-sm font-medium text-muted-foreground mb-2">Filename</h3>
              <p className="text-base font-medium text-[#111613]">{document.filename}</p>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <h3 className="text-sm font-medium text-muted-foreground mb-2">Format</h3>
                <Badge variant="outline" className="uppercase">
                  {document.format}
                </Badge>
              </div>

              <div>
                <h3 className="text-sm font-medium text-muted-foreground mb-2">Status</h3>
                <Badge className={`${getStatusColor()} bg-transparent border-current`}>
                  {document.status.replace(/_/g, " ").toUpperCase()}
                </Badge>
              </div>
            </div>
          </div>

          <Separator />

          {/* Metadata */}
          <div>
            <h3 className="text-sm font-semibold text-[#111613] mb-3">Metadata</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-muted-foreground">System</p>
                <p className="text-sm font-medium text-[#111613]">{document.system}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Module</p>
                <p className="text-sm font-medium text-[#111613]">{document.module}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Version</p>
                <p className="text-sm font-medium text-[#111613]">
                  {document.version || "N/A"}
                </p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Collection</p>
                <p className="text-sm font-medium text-[#111613]">{document.collection}</p>
              </div>
            </div>
          </div>

          <Separator />

          {/* Processing Progress */}
          <div>
            <h3 className="text-sm font-semibold text-[#111613] mb-3">Processing Status</h3>
            
            {document.status === "completed" ? (
              <>
                <div className="flex items-center gap-2 text-[#37A533]">
                  <div className="flex-1">
                    <Progress value={100} className="h-2 bg-[#37A533]" />
                  </div>
                  <span className="text-sm font-medium">100%</span>
                </div>
                <p className="text-sm text-muted-foreground mt-2">
                  Chunks: {document.chunks_processed || 0}
                </p>
              </>
            ) : document.status === "failed" ? (
              <div className="flex items-center gap-2 text-red-600 bg-red-50 p-3 rounded-lg">
                <AlertCircle className="h-5 w-5" />
                <span className="text-sm">Processing failed</span>
              </div>
            ) : document.status === "pending" ? (
              <div className="flex items-center gap-2 text-gray-500 bg-gray-50 p-3 rounded-lg">
                <Loader2 className="h-5 w-5 animate-spin" />
                <span className="text-sm">Waiting to start...</span>
              </div>
            ) : (
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <Loader2 className="h-4 w-4 animate-spin text-[#37A533]" />
                  <div className="flex-1">
                    <Progress value={getProgress()} className="h-2" />
                  </div>
                  <span className="text-sm font-medium text-muted-foreground">
                    {getProgress()}%
                  </span>
                </div>
                <p className="text-sm text-muted-foreground">
                  {document.chunks_processed && document.chunks_processed <= 5
                    ? `Step ${document.chunks_processed}/5`
                    : "Processing..."}
                </p>
              </div>
            )}

            <div className="mt-4">
              <p className="text-sm text-muted-foreground">Created</p>
              <p className="text-sm font-medium text-[#111613]">
                {formatDate(document.created_at)}
              </p>
            </div>
          </div>
        </div>

        <DialogFooter className="gap-2">
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={isDeleting}
          >
            Close
          </Button>
          <Button
            variant="destructive"
            onClick={handleDelete}
            disabled={isDeleting}
            className="bg-red-600 hover:bg-red-700"
          >
            {isDeleting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Deleting...
              </>
            ) : (
              <>
                <Trash2 className="mr-2 h-4 w-4" />
                Delete Document
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
