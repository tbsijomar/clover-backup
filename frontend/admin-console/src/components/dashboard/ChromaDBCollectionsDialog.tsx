
/**
 * ChromaDB Collections Dialog Component
 * Displays all ChromaDB collections and their documents
 */

import { useEffect, useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Input } from "@/components/ui/input";
import {
  Loader2,
  Database,
  FileText,
  ChevronRight,
  Search,
  RefreshCw,
} from "lucide-react";
import { toast } from "sonner";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { dashboardApi } from "@/lib/api";
import type { ChromaDBCollection, ChromaDBDocument } from "@/lib/types";

interface ChromaDBCollectionsDialogProps {
  open: boolean;
  onClose: () => void;
}

export function ChromaDBCollectionsDialog({
  open,
  onClose,
}: ChromaDBCollectionsDialogProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [collections, setCollections] = useState<ChromaDBCollection[]>([]);
  const [selectedCollection, setSelectedCollection] = useState<string | null>(null);
  const [documents, setDocuments] = useState<ChromaDBDocument[]>([]);
  const [loadingDocuments, setLoadingDocuments] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [expandedDocs, setExpandedDocs] = useState<Set<string>>(new Set());

  useEffect(() => {
    if (open) {
      loadCollections();
    }
  }, [open]);

  const loadCollections = async () => {
    setIsLoading(true);
    try {
      // Call the API to get ChromaDB collections
      const response = await dashboardApi.getChromaDBCollections();
      setCollections(response.collections);
    } catch (error) {
      console.error("Failed to load ChromaDB collections:", error);
      toast.error("Failed to load collections");

      // Fallback to mock data if API fails
      const mockCollections: ChromaDBCollection[] = [
        {
          name: "pnx_collection",
          document_count: 1453,
          metadata: {
            domain: "direc_internalcls",
            description: "People Navee X documentation",
            hnsw_space: "cosine",
          },
        },
        {
          name: "sap_collection",
          document_count: 892,
          metadata: {
            domain: "direc_internalcls",
            description: "SAP B1 documentation",
            hnsw_space: "cosine",
          },
        },
        {
          name: "clover_docs",
          document_count: 567,
          metadata: {
            domain: "direc_internalcls",
            description: "Project Clover documentation",
            hnsw_space: "cosine",
          },
        },
        {
          name: "lark_collection",
          document_count: 234,
          metadata: {
            domain: "direc_internalcls",
            description: "Lark platform documentation",
            hnsw_space: "cosine",
          },
        },
      ];

      setCollections(mockCollections);
    } finally {
      setIsLoading(false);
    }
  };

  const loadDocuments = async (collectionName: string) => {
    setLoadingDocuments(true);
    setSelectedCollection(collectionName);
    setDocuments([]);

    try {
      // Call the API to get documents from the collection
      const response = await dashboardApi.getChromaDBCollectionDocuments(collectionName, 1, 50);
      setDocuments(response.documents);
    } catch (error) {
      console.error("Failed to load documents:", error);
      toast.error("Failed to load documents");

      // Fallback to mock documents if API fails
      const mockDocuments: ChromaDBDocument[] = [
        {
          id: "doc-1",
          content: "To configure GL mapping in People Navee X, navigate to the General Ledger module and select Account Mapping from the configuration menu. Ensure all required accounts are mapped before proceeding with transactions.",
          metadata: {
            source_filename: "PNX_GL_Config_Guide.pdf",
            system: "People Navee X",
            module: "General Ledger",
            page: 42,
            chunk_index: 12,
            tags: "configuration, gl-mapping",
          },
        },
        {
          id: "doc-2",
          content: "The payroll posting process automatically creates journal entries based on configured GL accounts. Review the posting preview before finalizing to ensure accuracy.",
          metadata: {
            source_filename: "PNX_Payroll_Manual.pdf",
            system: "People Navee X",
            module: "Payroll",
            page: 78,
            chunk_index: 34,
            tags: "payroll, posting",
          },
        },
        {
          id: "doc-3",
          content: "User roles can be configured in the Administration module. Each role has specific permissions that control access to various system features and data.",
          metadata: {
            source_filename: "PNX_Admin_Guide.pdf",
            system: "People Navee X",
            module: "Administration",
            page: 15,
            chunk_index: 5,
            tags: "security, user-management",
          },
        },
      ];

      setDocuments(mockDocuments);
    } finally {
      setLoadingDocuments(false);
    }
  };

  const toggleDocExpanded = (docId: string) => {
    setExpandedDocs((prev) => {
      const next = new Set(prev);
      if (next.has(docId)) {
        next.delete(docId);
      } else {
        next.add(docId);
      }
      return next;
    });
  };

  const filteredDocuments = documents.filter(
    (doc) =>
      doc.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
      JSON.stringify(doc.metadata).toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-6xl max-h-[90vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Database className="h-5 w-5 text-[#37A533]" />
            <DialogTitle>ChromaDB Collections</DialogTitle>
          </div>
          <DialogDescription>
            Browse collections and documents in the vector database
          </DialogDescription>
        </DialogHeader>

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-[#37A533]" />
          </div>
        ) : (
          <div className="grid grid-cols-12 gap-4 flex-1 min-h-0">
            {/* Collections list - Left sidebar */}
            <div className="col-span-4 border-r pr-4 flex flex-col">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium">
                  Collections ({collections.length})
                </h3>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={loadCollections}
                  className="h-8 w-8 p-0"
                >
                  <RefreshCw className="h-4 w-4" />
                </Button>
              </div>

              <ScrollArea className="flex-1">
                <div className="space-y-2">
                  {collections.map((collection) => (
                    <Card
                      key={collection.name}
                      className={`cursor-pointer transition-colors hover:bg-secondary/20 ${
                        selectedCollection === collection.name
                          ? "border-[#37A533] bg-[#37A533]/5"
                          : ""
                      }`}
                      onClick={() => loadDocuments(collection.name)}
                    >
                      <CardHeader className="p-4">
                        <div className="flex items-start justify-between">
                          <div className="space-y-1 flex-1">
                            <CardTitle className="text-sm font-medium">
                              {collection.name}
                            </CardTitle>
                            <CardDescription className="text-xs">
                              {collection.document_count.toLocaleString()} documents
                            </CardDescription>
                          </div>
                          <ChevronRight className="h-4 w-4 text-muted-foreground" />
                        </div>

                        {!!collection.metadata?.description && (
                          <p className="text-xs text-muted-foreground mt-2">
                            {String(collection.metadata.description)}
                          </p>
                        )}
                      </CardHeader>
                    </Card>
                  ))}
                </div>
              </ScrollArea>
            </div>

            {/* Documents viewer - Right panel */}
            <div className="col-span-8 flex flex-col min-h-0">
              {selectedCollection ? (
                <>
                  <div className="space-y-3 mb-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-medium">
                        Documents in {selectedCollection}
                      </h3>
                      <Badge variant="secondary">
                        {filteredDocuments.length} shown
                      </Badge>
                    </div>

                    {/* Search */}
                    <div className="relative">
                      <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                      <Input
                        placeholder="Search documents..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="pl-8"
                      />
                    </div>
                  </div>

                  {loadingDocuments ? (
                    <div className="flex items-center justify-center py-12">
                      <Loader2 className="h-6 w-6 animate-spin text-[#37A533]" />
                    </div>
                  ) : (
                    <ScrollArea className="flex-1">
                      <div className="space-y-3">
                        {filteredDocuments.map((doc) => (
                          <Card key={doc.id} className="overflow-hidden">
                            <Collapsible
                              open={expandedDocs.has(doc.id)}
                              onOpenChange={() => toggleDocExpanded(doc.id)}
                            >
                              <CollapsibleTrigger asChild>
                                <CardHeader className="cursor-pointer hover:bg-secondary/20 p-4">
                                  <div className="flex items-start gap-3">
                                    <FileText className="h-4 w-4 text-muted-foreground mt-1 flex-shrink-0" />
                                    <div className="flex-1 min-w-0">
                                      <p className="text-sm line-clamp-2">
                                        {doc.content}
                                      </p>
                                      <div className="flex flex-wrap gap-2 mt-2">
                                        {!!doc.metadata.system && (
                                          <Badge variant="outline" className="text-xs">
                                            {String(doc.metadata.system)}
                                          </Badge>
                                        )}
                                        {!!doc.metadata.module && (
                                          <Badge variant="secondary" className="text-xs">
                                            {String(doc.metadata.module)}
                                          </Badge>
                                        )}
                                      </div>
                                    </div>
                                    <ChevronRight
                                      className={`h-4 w-4 text-muted-foreground transition-transform ${
                                        expandedDocs.has(doc.id) ? "rotate-90" : ""
                                      }`}
                                    />
                                  </div>
                                </CardHeader>
                              </CollapsibleTrigger>

                              <CollapsibleContent>
                                <Separator />
                                <CardContent className="p-4 space-y-3">
                                  <div>
                                    <h4 className="text-xs font-medium mb-2">Full Text</h4>
                                    <p className="text-sm text-muted-foreground">
                                      {doc.content}
                                    </p>
                                  </div>

                                  <Separator />

                                  <div>
                                    <h4 className="text-xs font-medium mb-2">Metadata</h4>
                                    <div className="grid grid-cols-2 gap-2 text-xs">
                                      {Object.entries(doc.metadata).map(([key, value]) => (
                                        <div key={key} className="flex flex-col">
                                          <span className="text-muted-foreground">{key}</span>
                                          <span className="font-mono">
                                            {typeof value === "object"
                                              ? JSON.stringify(value)
                                              : String(value)}
                                          </span>
                                        </div>
                                      ))}
                                    </div>
                                  </div>
                                </CardContent>
                              </CollapsibleContent>
                            </Collapsible>
                          </Card>
                        ))}

                        {filteredDocuments.length === 0 && (
                          <div className="text-center py-8 text-muted-foreground">
                            No documents found
                          </div>
                        )}
                      </div>
                    </ScrollArea>
                  )}
                </>
              ) : (
                <div className="flex items-center justify-center h-full text-muted-foreground">
                  <div className="text-center space-y-2">
                    <Database className="h-12 w-12 mx-auto opacity-20" />
                    <p className="text-sm">Select a collection to view documents</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
