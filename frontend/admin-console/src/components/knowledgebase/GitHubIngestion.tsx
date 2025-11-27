/**
 * GitHub Repository Ingestion Component
 * Handles GitHub repository ingestion with pattern filtering and metadata configuration
 */

import { useState } from "react";
import { GitBranch, Loader2, Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { knowledgeBaseApi } from "@/lib/api";
import { toast } from "sonner";

interface GitHubIngestionProps {
  onIngestionSuccess?: () => void;
}

export function GitHubIngestion({ onIngestionSuccess }: GitHubIngestionProps) {
  const [isIngesting, setIsIngesting] = useState(false);

  // Repository details
  const [repoUrl, setRepoUrl] = useState("");
  const [branch, setBranch] = useState("");
  const [collectionName, setCollectionName] = useState("");
  const [systemName, setSystemName] = useState("");

  // Pattern filters
  const [excludePatterns, setExcludePatterns] = useState<string[]>([]);
  const [excludeInput, setExcludeInput] = useState("");
  const [includePatterns, setIncludePatterns] = useState<string[]>([]);
  const [includeInput, setIncludeInput] = useState("");

  // Metadata
  const [metadataTags, setMetadataTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState("");

  // Common exclude patterns
  const commonExcludes = [
    "node_modules/*",
    "venv/*",
    ".venv/*",
    "__pycache__/*",
    "*.log",
    "*.lock",
    "dist/*",
    "build/*",
    "*.min.js",
    ".git/*",
    ".env",
    "*.pyc"
  ];

  // Common include patterns
  const commonIncludes = [
    "*.py",
    "*.js",
    "*.ts",
    "*.tsx",
    "*.jsx",
    "*.java",
    "*.go",
    "*.rs",
    "*.cpp",
    "*.c",
    "*.md",
    "*.txt"
  ];

  const handleAddExcludePattern = (pattern: string) => {
    if (!pattern.trim()) {
      toast.error("Please enter a pattern");
      return;
    }
    if (excludePatterns.includes(pattern)) {
      toast.warning("This exclude pattern has already been added");
      return;
    }
    setExcludePatterns([...excludePatterns, pattern]);
    setExcludeInput("");
  };

  const handleRemoveExcludePattern = (pattern: string) => {
    setExcludePatterns(excludePatterns.filter(p => p !== pattern));
  };

  const handleAddIncludePattern = (pattern: string) => {
    if (!pattern.trim()) {
      toast.error("Please enter a pattern");
      return;
    }
    if (includePatterns.includes(pattern)) {
      toast.warning("This include pattern has already been added");
      return;
    }
    setIncludePatterns([...includePatterns, pattern]);
    setIncludeInput("");
  };

  const handleRemoveIncludePattern = (pattern: string) => {
    setIncludePatterns(includePatterns.filter(p => p !== pattern));
  };

  const handleAddTag = (tag: string) => {
    if (!tag.trim()) {
      toast.error("Please enter a tag");
      return;
    }
    if (metadataTags.includes(tag)) {
      toast.warning("This tag has already been added");
      return;
    }
    setMetadataTags([...metadataTags, tag]);
    setTagInput("");
  };

  const handleRemoveTag = (tag: string) => {
    setMetadataTags(metadataTags.filter(t => t !== tag));
  };

  const handleIngest = async () => {
    // Validation
    if (!repoUrl.trim()) {
      toast.error("Please enter a GitHub repository URL");
      return;
    }

    if (!collectionName.trim()) {
      toast.error("Please select a collection name");
      return;
    }

    if (!systemName.trim()) {
      toast.error("Please select a system name");
      return;
    }

    // Validate GitHub URL
    const githubUrlPattern = /^https?:\/\/(www\.)?github\.com\/[\w-]+\/[\w.-]+/;
    if (!githubUrlPattern.test(repoUrl)) {
      toast.error("Please enter a valid GitHub repository URL");
      return;
    }

    setIsIngesting(true);

    try {
      await knowledgeBaseApi.ingestGitHubRepository({
        repo_url: repoUrl,
        collection_name: collectionName,
        exclude_patterns: excludePatterns.length > 0 ? excludePatterns : undefined,
        include_patterns: includePatterns.length > 0 ? includePatterns : undefined,
        branch: branch || undefined,
        metadata_tags: metadataTags.length > 0 ? metadataTags : undefined,
        system: systemName
      });

      toast.success("Repository ingestion started! Check Manage Documents for progress.");
      
      // Reset form
      setRepoUrl("");
      setBranch("");
      setExcludePatterns([]);
      setIncludePatterns([]);
      setMetadataTags([]);
      
      onIngestionSuccess?.();
    } catch (error: unknown) {
      console.error("GitHub ingestion error:", error);
      
      let errorMessage = "Failed to ingest repository";
      
      if (error instanceof Error) {
        errorMessage = error.message;
        
        // If it's an ApiError, try to get more details
        if ('data' in error && error.data && typeof error.data === 'object') {
          const apiError = error.data as { detail?: string; errors?: Array<{ field: string; message: string }> };
          if (apiError.detail) {
            errorMessage = apiError.detail;
          }
          if (apiError.errors && Array.isArray(apiError.errors)) {
            const fieldErrors = apiError.errors.map(e => `${e.field}: ${e.message}`).join(', ');
            errorMessage = `Validation error: ${fieldErrors}`;
          }
        }
      }
      
      toast.error(errorMessage);
    } finally {
      setIsIngesting(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <GitBranch className="h-5 w-5" />
          GitHub Repository Ingestion
        </CardTitle>
        <CardDescription>
          Ingest entire GitHub repositories into your knowledge base with pattern filtering
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Repository Details */}
        <div className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="repoUrl">Repository URL *</Label>
            <Input
              id="repoUrl"
              placeholder="https://github.com/owner/repository"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              disabled={isIngesting}
            />
            <p className="text-xs text-muted-foreground">
              Enter the full GitHub repository URL (e.g., https://github.com/octocat/Hello-World)
            </p>
          </div>

          <div className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="branch">Branch (optional)</Label>
              <Input
                id="branch"
                placeholder="main"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                disabled={isIngesting}
              />
              <p className="text-xs text-muted-foreground">
                Leave empty to use default branch
              </p>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="collectionName">Collection Name *</Label>
                <Select value={collectionName} onValueChange={setCollectionName} disabled={isIngesting}>
                  <SelectTrigger id="collectionName">
                    <SelectValue placeholder="Select a collection" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="pnx_collection">pnx_collection</SelectItem>
                    <SelectItem value="sap_collection">sap_collection</SelectItem>
                    <SelectItem value="clover_docs">clover_docs</SelectItem>
                    <SelectItem value="lark_collection">lark_collection</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="systemName">System Name *</Label>
                <Select value={systemName} onValueChange={setSystemName} disabled={isIngesting}>
                  <SelectTrigger id="systemName">
                    <SelectValue placeholder="Select a system" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="SAP B1">SAP B1</SelectItem>
                    <SelectItem value="People Navee X">People Navee X</SelectItem>
                    <SelectItem value="People Navee v10">People Navee v10</SelectItem>
                    <SelectItem value="People Navee v12">People Navee v12</SelectItem>
                    <SelectItem value="Clover">Clover</SelectItem>
                    <SelectItem value="Lark">Lark</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
        </div>

        {/* Exclude Patterns */}
        <div className="space-y-2">
          <Label>Exclude Patterns</Label>
          <div className="flex gap-2">
            <Input
              placeholder="e.g., node_modules/*, *.log, venv/"
              value={excludeInput}
              onChange={(e) => setExcludeInput(e.target.value)}
              onKeyPress={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  handleAddExcludePattern(excludeInput);
                }
              }}
              disabled={isIngesting}
            />
            <Button
              type="button"
              size="icon"
              onClick={() => handleAddExcludePattern(excludeInput)}
              disabled={isIngesting || !excludeInput}
            >
              <Plus className="h-4 w-4" />
            </Button>
          </div>
          
          {/* Common exclude patterns */}
          <div className="flex flex-wrap gap-2 mt-2">
            <p className="text-xs text-muted-foreground w-full">Quick add:</p>
            {commonExcludes.map((pattern) => (
              <Badge
                key={pattern}
                variant="outline"
                className="cursor-pointer hover:bg-secondary"
                onClick={() => handleAddExcludePattern(pattern)}
              >
                {pattern}
              </Badge>
            ))}
          </div>

          {/* Selected exclude patterns */}
          {excludePatterns.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-2 p-3 bg-secondary/20 rounded-md">
              {excludePatterns.map((pattern) => (
                <Badge key={pattern} variant="secondary" className="gap-1">
                  {pattern}
                  <X
                    className="h-3 w-3 cursor-pointer"
                    onClick={() => handleRemoveExcludePattern(pattern)}
                  />
                </Badge>
              ))}
            </div>
          )}
        </div>

        {/* Include Patterns */}
        <div className="space-y-2">
          <Label>Include Patterns (optional)</Label>
          <div className="flex gap-2">
            <Input
              placeholder="e.g., *.py, *.js, *.md"
              value={includeInput}
              onChange={(e) => setIncludeInput(e.target.value)}
              onKeyPress={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  handleAddIncludePattern(includeInput);
                }
              }}
              disabled={isIngesting}
            />
            <Button
              type="button"
              size="icon"
              onClick={() => handleAddIncludePattern(includeInput)}
              disabled={isIngesting || !includeInput}
            >
              <Plus className="h-4 w-4" />
            </Button>
          </div>

          {/* Common include patterns */}
          <div className="flex flex-wrap gap-2 mt-2">
            <p className="text-xs text-muted-foreground w-full">Quick add:</p>
            {commonIncludes.map((pattern) => (
              <Badge
                key={pattern}
                variant="outline"
                className="cursor-pointer hover:bg-secondary"
                onClick={() => handleAddIncludePattern(pattern)}
              >
                {pattern}
              </Badge>
            ))}
          </div>

          {/* Selected include patterns */}
          {includePatterns.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-2 p-3 bg-secondary/20 rounded-md">
              {includePatterns.map((pattern) => (
                <Badge key={pattern} variant="secondary" className="gap-1">
                  {pattern}
                  <X
                    className="h-3 w-3 cursor-pointer"
                    onClick={() => handleRemoveIncludePattern(pattern)}
                  />
                </Badge>
              ))}
            </div>
          )}
          <p className="text-xs text-muted-foreground">
            Leave empty to include all files (respecting exclude patterns)
          </p>
        </div>

        {/* Metadata Tags */}
        <div className="space-y-4">
          <div className="space-y-2">
            <Label>Metadata Tags</Label>
            <div className="flex gap-2">
              <Input
                placeholder="Add tag (e.g., documentation, api, tutorial)"
                value={tagInput}
                onChange={(e) => setTagInput(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    handleAddTag(tagInput);
                  }
                }}
                disabled={isIngesting}
              />
              <Button
                type="button"
                size="icon"
                onClick={() => handleAddTag(tagInput)}
                disabled={isIngesting || !tagInput}
              >
                <Plus className="h-4 w-4" />
              </Button>
            </div>
            {metadataTags.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-2">
                {metadataTags.map((tag) => (
                  <Badge key={tag} variant="secondary" className="gap-1">
                    {tag}
                    <X
                      className="h-3 w-3 cursor-pointer"
                      onClick={() => handleRemoveTag(tag)}
                    />
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Action Button */}
        <Button
          onClick={handleIngest}
          disabled={isIngesting || !repoUrl || !collectionName}
          className="w-full"
          size="lg"
        >
          {isIngesting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Ingesting Repository...
            </>
          ) : (
            <>
              <GitBranch className="mr-2 h-4 w-4" />
              Ingest Repository
            </>
          )}
        </Button>

        <p className="text-xs text-muted-foreground text-center">
          This will fetch the repository content, parse files, and store them in ChromaDB.
          The process may take a few minutes depending on repository size.
        </p>
      </CardContent>
    </Card>
  );
}
