/**
 * Knowledge Base Management Page
 * Allows admins to upload documents and manage the knowledge base
 */

import { useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { DocumentUpload } from "@/components/knowledgebase/DocumentUpload";
import { DocumentList } from "@/components/knowledgebase/DocumentList";
import { GitHubIngestion } from "@/components/knowledgebase/GitHubIngestion";
import { Database, Upload, GitBranch } from "lucide-react";

export default function KnowledgeBasePage() {
  const [activeTab, setActiveTab] = useState<string>("upload");
  const [refreshTrigger, setRefreshTrigger] = useState<number>(0);

  // Callback to refresh the document list after successful upload
  const handleUploadSuccess = () => {
    setRefreshTrigger((prev) => prev + 1);
    setActiveTab("manage");
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-[#111613]">Knowledge Base</h1>
        <p className="text-muted-foreground mt-2">
          Upload and manage documents for the AI agent's knowledge base
        </p>
      </div>

      {/* Main Content */}
      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList className="grid w-full max-w-2xl grid-cols-3">
          <TabsTrigger value="upload" className="gap-2">
            <Upload className="h-4 w-4" />
            Upload Documents
          </TabsTrigger>
          <TabsTrigger value="github" className="gap-2">
            <GitBranch className="h-4 w-4" />
            GitHub Repos
          </TabsTrigger>
          <TabsTrigger value="manage" className="gap-2">
            <Database className="h-4 w-4" />
            Manage Documents
          </TabsTrigger>
        </TabsList>

        <TabsContent value="upload" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-[#111613]">Upload New Documents</CardTitle>
              <CardDescription>
                Upload PDF, DOCX, PPTX, or Markdown files to the knowledge base. Set metadata before processing.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <DocumentUpload onUploadSuccess={handleUploadSuccess} />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="github" className="space-y-4">
          <GitHubIngestion onIngestionSuccess={handleUploadSuccess} />
        </TabsContent>

        <TabsContent value="manage" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-[#111613]">Document Library</CardTitle>
              <CardDescription>
                View, search, and manage documents in the knowledge base
              </CardDescription>
            </CardHeader>
            <CardContent>
              <DocumentList refreshTrigger={refreshTrigger} />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
