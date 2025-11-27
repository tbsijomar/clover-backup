/**
 * Document List Component
 * Displays and manages ingested documents with search and filters
 */

import { useState, useEffect, useRef } from "react";
import { Search, Filter, MoreVertical, Eye, Trash2, RefreshCw, Loader2, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { DocumentDetailsDialog } from "./DocumentDetailsDialog";
import { knowledgeBaseApi } from "@/lib/api";
import type { FileStatus, DocumentMetadata } from "@/lib/types";

interface DocumentListProps {
  refreshTrigger?: number;
}

// Transform backend job data to display format
interface DocumentItem {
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
}

export function DocumentList({ refreshTrigger }: DocumentListProps) {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [filteredDocs, setFilteredDocs] = useState<DocumentItem[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [formatFilter, setFormatFilter] = useState<string>("all");
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);
  const [isDetailsOpen, setIsDetailsOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const pollingIntervalRef = useRef<number | null>(null);

  // Load documents on mount and when refreshTrigger changes
  useEffect(() => {
    loadDocuments();
  }, [refreshTrigger]);

  // Set up polling for in-progress documents
  useEffect(() => {
    const hasInProgressDocs = documents.some((doc) =>
      ["parsing", "chunking", "extracting_metadata", "embedding", "storing"].includes(doc.status)
    );

    if (hasInProgressDocs) {
      // Start polling every 3 seconds (silent to avoid loading spinner)
      pollingIntervalRef.current = setInterval(() => {
        loadDocuments(true);
      }, 3000);
    } else {
      // Stop polling if no in-progress documents
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
    }

    // Cleanup on unmount
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, [documents]);

  // Apply filters
  useEffect(() => {
    let filtered = documents;

    // Search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(
        (doc) =>
          doc.filename.toLowerCase().includes(query) ||
          doc.system.toLowerCase().includes(query) ||
          doc.module.toLowerCase().includes(query)
      );
    }

    // Status filter
    if (statusFilter !== "all") {
      filtered = filtered.filter((doc) => doc.status === statusFilter);
    }

    // Format filter
    if (formatFilter !== "all") {
      filtered = filtered.filter((doc) => doc.format === formatFilter);
    }

    setFilteredDocs(filtered);
  }, [documents, searchQuery, statusFilter, formatFilter]);

  const loadDocuments = async (silent = false) => {
    if (!silent) setIsLoading(true);
    
    try {
      // Fetch all jobs from the backend
      const jobs = await knowledgeBaseApi.getAllJobs();
      
      // Transform jobs to document items
      const docs: DocumentItem[] = jobs.flatMap((job) => {
        const collectionName = (job.progress?.collection_name as string) || "clover_docs";
        const additionalMetadata = (job.progress?.additional_metadata as DocumentMetadata) || {};
        
        // Each job may have multiple files
        return job.files.map((file) => {
          const filename = file.filename || "Unknown";
          const format = filename.split(".").pop()?.toLowerCase() || "unknown";
          
          return {
            id: job.job_id,
            filename,
            format,
            status: job.status,
            system: additionalMetadata.system || "Unknown",
            module: additionalMetadata.module || "Unknown",
            version: additionalMetadata.version || "",
            chunks_total: (job.progress?.chunks_created as number) || null,
            chunks_processed: (job.progress?.chunks_processed as number) || null,
            created_at: job.created_at || new Date().toISOString(),
            collection: collectionName,
          };
        });
      });

      // Only update state if data has actually changed
      setDocuments(prevDocs => {
        const hasChanged = JSON.stringify(prevDocs) !== JSON.stringify(docs);
        return hasChanged ? docs : prevDocs;
      });
    } catch (error) {
      console.error("Failed to load documents:", error);
      // Keep existing documents on error
    } finally {
      if (!silent) setIsLoading(false);
    }
  };

  const handleViewDetails = (doc: DocumentItem) => {
    setSelectedDoc(doc);
    setIsDetailsOpen(true);
  };

  const handleDelete = async (doc: DocumentItem) => {
    if (!confirm(`Are you sure you want to delete "${doc.filename}"? This action cannot be undone.`)) {
      return;
    }

    try {
      // Call API to delete/rollback document
      await knowledgeBaseApi.rollbackJob(doc.id);

      // Remove from local state after successful deletion
      setDocuments((prev) => prev.filter((d) => d.id !== doc.id));
      console.log("Deleted document:", doc.id);
    } catch (error) {
      console.error("Failed to delete document:", error);
      alert("Failed to delete document. Please try again.");
    }
  };

  const handleRetry = async (doc: DocumentItem) => {
    if (!confirm(`Retry ingestion for "${doc.filename}"?`)) {
      return;
    }

    try {
      await knowledgeBaseApi.retryJob(doc.id);
      
      // Reload documents to show updated status
      await loadDocuments(false);
      
      console.log("Retrying document:", doc.id);
    } catch (error) {
      console.error("Failed to retry document:", error);
      alert("Failed to retry document. The source file may no longer exist.");
    }
  };

  const getStatusBadge = (status: FileStatus) => {
    const variants: Record<FileStatus, { variant: string; className: string }> = {
      completed: { variant: "default", className: "bg-[#37A533] hover:bg-[#1E651C]" },
      pending: { variant: "secondary", className: "bg-gray-400" },
      parsing: { variant: "default", className: "bg-blue-500" },
      chunking: { variant: "default", className: "bg-blue-500" },
      extracting_metadata: { variant: "default", className: "bg-blue-500" },
      embedding: { variant: "default", className: "bg-blue-500" },
      storing: { variant: "default", className: "bg-blue-500" },
      failed: { variant: "destructive", className: "bg-red-600" },
    };

    const config = variants[status] || variants.pending;

    return (
      <Badge className={config.className}>
        {status.replace(/_/g, " ").toUpperCase()}
      </Badge>
    );
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    // Convert to Manila timezone (Asia/Manila)
    return new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Asia/Manila",
      timeZoneName: "short"
    }).format(date);
  };

  return (
    <div className="space-y-4">
      {/* Filters and Search */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search documents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9"
          />
        </div>

        <div className="flex gap-2">
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="w-[150px]">
              <Filter className="mr-2 h-4 w-4" />
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
              <SelectItem value="parsing">Processing</SelectItem>
              <SelectItem value="pending">Pending</SelectItem>
              <SelectItem value="failed">Failed</SelectItem>
            </SelectContent>
          </Select>

          <Select value={formatFilter} onValueChange={setFormatFilter}>
            <SelectTrigger className="w-[130px]">
              <SelectValue placeholder="Format" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Formats</SelectItem>
              <SelectItem value="pdf">PDF</SelectItem>
              <SelectItem value="docx">DOCX</SelectItem>
              <SelectItem value="pptx">PPTX</SelectItem>
            </SelectContent>
          </Select>

          <Button
            variant="outline"
            size="icon"
            onClick={() => loadDocuments(false)}
            disabled={isLoading}
            className="border-[#37A533] text-[#37A533] hover:bg-[#37A533] hover:text-white"
          >
            <RefreshCw className={`h-4 w-4 ${isLoading ? "animate-spin" : ""}`} />
          </Button>
        </div>
      </div>

      {/* Documents Table */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Filename</TableHead>
              <TableHead>System</TableHead>
              <TableHead>Module</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Progress</TableHead>
              <TableHead>Created</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                  Loading documents...
                </TableCell>
              </TableRow>
            ) : filteredDocs.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                  {searchQuery || statusFilter !== "all" || formatFilter !== "all"
                    ? "No documents match your filters"
                    : "No documents uploaded yet"}
                </TableCell>
              </TableRow>
            ) : (
              filteredDocs.map((doc) => (
                <TableRow key={doc.id}>
                  <TableCell className="font-medium">
                    <div className="flex flex-col">
                      <span className="text-[#111613]">{doc.filename}</span>
                      <span className="text-xs text-muted-foreground uppercase">
                        {doc.format}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell>{doc.system}</TableCell>
                  <TableCell>{doc.module}</TableCell>
                  <TableCell>{getStatusBadge(doc.status)}</TableCell>
                  <TableCell>
                    {doc.status === "completed" ? (
                      <span className="text-sm text-[#37A533] font-medium">100%</span>
                    ) : doc.status === "failed" ? (
                      <span className="text-sm text-red-600 font-medium">Failed</span>
                    ) : doc.status === "pending" ? (
                      <span className="text-sm text-gray-500 font-medium">Pending...</span>
                    ) : (
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <Loader2 className="h-3 w-3 animate-spin text-[#37A533]" />
                          <span className="text-sm text-muted-foreground">
                            {/* Calculate progress: steps 0-5, where completed=5 */}
                            {doc.chunks_processed && doc.chunks_total 
                              ? doc.chunks_processed <= 5 
                                ? `Step ${doc.chunks_processed}/5`
                                : `${Math.round((doc.chunks_processed / doc.chunks_total) * 100)}%`
                              : "Processing..."}
                          </span>
                        </div>
                        <Progress 
                          value={
                            doc.chunks_processed && doc.chunks_total
                              ? doc.chunks_processed <= 5
                                ? (doc.chunks_processed / 5) * 100  // Steps 1-5 = 0-100%
                                : 100
                              : 10
                          } 
                          className="h-1" 
                        />
                      </div>
                    )}
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {formatDate(doc.created_at)}
                  </TableCell>
                  <TableCell className="text-right">
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon">
                          <MoreVertical className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => handleViewDetails(doc)}>
                          <Eye className="mr-2 h-4 w-4" />
                          View Details
                        </DropdownMenuItem>
                        {doc.status === "failed" && (
                          <DropdownMenuItem onClick={() => handleRetry(doc)}>
                            <RotateCcw className="mr-2 h-4 w-4" />
                            Retry
                          </DropdownMenuItem>
                        )}
                        <DropdownMenuItem
                          onClick={() => handleDelete(doc)}
                          className="text-red-600"
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          Delete
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Document Details Dialog */}
      {selectedDoc && (
        <DocumentDetailsDialog
          document={selectedDoc}
          open={isDetailsOpen}
          onOpenChange={setIsDetailsOpen}
          onDeleted={() => {
            setDocuments((prev) => prev.filter((d) => d.id !== selectedDoc.id));
            setIsDetailsOpen(false);
          }}
        />
      )}
    </div>
  );
}
