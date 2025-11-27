/**
 * Documents Management Page
 * Allows admins to view and manage their uploaded documents
 */

import { useEffect, useState } from "react";
import { documentApi } from "@/lib/api";
import type { Document, DocumentStatus } from "@/lib/types";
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
  MoreVertical,
  CheckCircle,
  XCircle,
  Clock,
  FileText,
  Trash2,
  Eye,
  Image as ImageIcon,
  AlertCircle,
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
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { toast } from "sonner";

const getStatusIcon = (status: DocumentStatus) => {
  switch (status) {
    case "completed":
      return <CheckCircle className="h-4 w-4 text-green-600" />;
    case "failed":
      return <XCircle className="h-4 w-4 text-red-600" />;
    case "deleted":
      return <Trash2 className="h-4 w-4 text-gray-600" />;
    default:
      return <Clock className="h-4 w-4 text-yellow-600" />;
  }
};

const getStatusColor = (status: DocumentStatus) => {
  switch (status) {
    case "completed":
      return "bg-green-500/10 text-green-700 border-green-500/20";
    case "failed":
      return "bg-red-500/10 text-red-700 border-red-500/20";
    case "deleted":
      return "bg-gray-500/10 text-gray-700 border-gray-500/20";
    default:
      return "bg-yellow-500/10 text-yellow-700 border-yellow-500/20";
  }
};

const formatFileSize = (bytes: number): string => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
};

export function DocumentsPage() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [page, setPage] = useState(1);
  const [totalDocuments, setTotalDocuments] = useState(0);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [imagesDialogOpen, setImagesDialogOpen] = useState(false);
  const [selectedDocument, setSelectedDocument] = useState<Document | null>(null);
  const [documentImages, setDocumentImages] = useState<Array<{ index: number; path: string; url: string }>>([]);
  const pageSize = 20;

  const loadDocuments = async () => {
    try {
      setIsLoading(true);
      const params: { page: number; page_size: number; status?: string } = {
        page,
        page_size: pageSize,
      };

      if (statusFilter !== "all") params.status = statusFilter;

      const response = await documentApi.list(params);
      setDocuments(response.documents);
      setTotalDocuments(response.total);
      setError("");
    } catch (err) {
      setError("Failed to load documents");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, [page, statusFilter]);

  const handleDeleteDocument = async () => {
    if (!selectedDocument) return;

    try {
      const result = await documentApi.delete(selectedDocument.id);

      if (result.deleted_from_postgres && result.deleted_from_chromadb && result.deleted_from_filesystem) {
        toast.success(`Document deleted successfully (${result.chromadb_chunks_deleted} chunks removed)`);
      } else {
        toast.warning("Document partially deleted. Check logs for details.");
      }

      loadDocuments();
      setDeleteDialogOpen(false);
      setSelectedDocument(null);
    } catch (err) {
      toast.error("Failed to delete document");
      console.error(err);
    }
  };

  const handleViewDocument = (document: Document) => {
    const viewUrl = documentApi.getViewUrl(document.id);
    window.open(viewUrl, "_blank");
  };

  const handleViewImages = async (document: Document) => {
    if (document.images_extracted === 0) {
      toast.info("No images extracted from this document");
      return;
    }

    try {
      const response = await documentApi.getImages(document.id);
      setDocumentImages(response.images);
      setSelectedDocument(document);
      setImagesDialogOpen(true);
    } catch (err) {
      toast.error("Failed to load images");
      console.error(err);
    }
  };

  const filteredDocuments = documents.filter((doc) => {
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      return (
        doc.original_filename.toLowerCase().includes(query) ||
        doc.filename.toLowerCase().includes(query)
      );
    }
    return true;
  });

  const totalPages = Math.ceil(totalDocuments / pageSize);

  return (
    <div className="container mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">My Documents</h1>
          <p className="text-muted-foreground">Manage your uploaded documents and extracted content</p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle>Documents</CardTitle>
          <CardDescription>View and manage all your uploaded documents</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between mb-6">
            {/* Search */}
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search by filename..."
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
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="uploading">Uploading</SelectItem>
                  <SelectItem value="parsing">Parsing</SelectItem>
                  <SelectItem value="failed">Failed</SelectItem>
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
          ) : filteredDocuments.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="mx-auto h-12 w-12 text-muted-foreground" />
              <h3 className="mt-4 text-lg font-semibold">No documents found</h3>
              <p className="text-muted-foreground">
                {searchQuery ? "Try adjusting your search query" : "Upload documents via the Knowledge Base page"}
              </p>
            </div>
          ) : (
            <>
              <div className="rounded-md border">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Filename</TableHead>
                      <TableHead>Format</TableHead>
                      <TableHead>Size</TableHead>
                      <TableHead>Collection</TableHead>
                      <TableHead>Chunks</TableHead>
                      <TableHead>Images</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Uploaded</TableHead>
                      <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {filteredDocuments.map((document) => (
                      <TableRow key={document.id}>
                        <TableCell className="font-medium max-w-xs truncate">
                          {document.original_filename}
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline">{document.file_format.toUpperCase()}</Badge>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {formatFileSize(document.file_size_bytes)}
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground max-w-xs truncate">
                          {document.chromadb_collection || "-"}
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline" className="bg-blue-500/10 text-blue-700 border-blue-500/20">
                            {document.chromadb_doc_count || 0}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline" className="bg-purple-500/10 text-purple-700 border-purple-500/20">
                            {document.images_extracted || 0}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            {getStatusIcon(document.status)}
                            <Badge variant="outline" className={getStatusColor(document.status)}>
                              {document.status}
                            </Badge>
                          </div>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {new Date(document.created_at).toLocaleDateString()}
                        </TableCell>
                        <TableCell className="text-right">
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="sm">
                                <MoreVertical className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              {document.status === "completed" && (
                                <>
                                  <DropdownMenuItem onClick={() => handleViewDocument(document)}>
                                    <Eye className="mr-2 h-4 w-4" />
                                    View File
                                  </DropdownMenuItem>
                                  {document.images_extracted > 0 && (
                                    <DropdownMenuItem onClick={() => handleViewImages(document)}>
                                      <ImageIcon className="mr-2 h-4 w-4" />
                                      View Images ({document.images_extracted})
                                    </DropdownMenuItem>
                                  )}
                                  <DropdownMenuSeparator />
                                </>
                              )}
                              {document.status === "failed" && document.error_message && (
                                <>
                                  <DropdownMenuItem
                                    onClick={() => {
                                      toast.error(document.error_message || "Unknown error");
                                    }}
                                  >
                                    <AlertCircle className="mr-2 h-4 w-4" />
                                    View Error
                                  </DropdownMenuItem>
                                  <DropdownMenuSeparator />
                                </>
                              )}
                              <DropdownMenuItem
                                onClick={() => {
                                  setSelectedDocument(document);
                                  setDeleteDialogOpen(true);
                                }}
                                className="text-red-600"
                              >
                                <Trash2 className="mr-2 h-4 w-4" />
                                Delete
                              </DropdownMenuItem>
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
                    {Math.min(page * pageSize, totalDocuments)} of {totalDocuments} documents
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

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Document?</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete <strong>{selectedDocument?.original_filename}</strong>?
              <br />
              <br />
              This will:
              <ul className="list-disc list-inside mt-2 space-y-1">
                <li>Remove the document from the database</li>
                <li>Delete all {selectedDocument?.chromadb_doc_count || 0} chunks from ChromaDB</li>
                <li>Remove the file and {selectedDocument?.images_extracted || 0} extracted images from the filesystem</li>
              </ul>
              <br />
              <strong className="text-red-600">This action cannot be undone.</strong>
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel onClick={() => setSelectedDocument(null)}>
              Cancel
            </AlertDialogCancel>
            <AlertDialogAction onClick={handleDeleteDocument} className="bg-red-600 hover:bg-red-700">
              Yes, Delete Document
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Images Dialog */}
      <Dialog open={imagesDialogOpen} onOpenChange={setImagesDialogOpen}>
        <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Extracted Images</DialogTitle>
            <DialogDescription>
              Images extracted from {selectedDocument?.original_filename}
            </DialogDescription>
          </DialogHeader>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4">
            {documentImages.map((image) => (
              <div key={image.index} className="border rounded-lg p-2">
                <img
                  src={image.url}
                  alt={`Image ${image.index + 1}`}
                  className="w-full h-auto rounded"
                />
                <p className="text-xs text-muted-foreground mt-2 text-center">
                  Image {image.index + 1}
                </p>
              </div>
            ))}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
