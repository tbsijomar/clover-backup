/**
 * Document Upload Component
 * Handles file upload with drag-drop, metadata configuration, and real-time progress
 */

import { useState, useCallback, useRef } from "react";
import { Upload, X, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { knowledgeBaseApi } from "@/lib/api";
import { toast } from "sonner";
import type {
  DocumentMetadata,
  FileStatus
} from "@/lib/types";

interface DocumentUploadProps {
  onUploadSuccess?: () => void;
}

interface FileWithMetadata {
  file: File;
  id: string;
  status: FileStatus;
  progress: number;
  jobId?: string;
  message?: string;
}

const ALLOWED_TYPES = [".pdf", ".docx", ".pptx", ".md"];
const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

export function DocumentUpload({ onUploadSuccess }: DocumentUploadProps) {
  const [files, setFiles] = useState<FileWithMetadata[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Metadata state
  const [collectionName, setCollectionName] = useState("");
  const [systemName, setSystemName] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [tagInput, setTagInput] = useState("");

  // Drag and drop handlers
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const droppedFiles = Array.from(e.dataTransfer.files);
    addFiles(droppedFiles);
  }, []);

  const handleFileInput = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const selectedFiles = Array.from(e.target.files);
      addFiles(selectedFiles);
    }
  }, []);

  const addFiles = (newFiles: File[]) => {
    const validFiles: FileWithMetadata[] = [];

    newFiles.forEach((file) => {
      // Validate file type
      const extension = `.${file.name.split(".").pop()?.toLowerCase()}`;
      if (!ALLOWED_TYPES.includes(extension)) {
        toast.error(`File type not supported: ${file.name}`);
        return;
      }

      // Validate file size
      if (file.size > MAX_FILE_SIZE) {
        toast.error(`File too large: ${file.name} (max 50MB)`);
        return;
      }

      validFiles.push({
        file,
        id: `${Date.now()}-${Math.random()}`,
        status: "pending",
        progress: 0,
      });
    });

    setFiles((prev) => [...prev, ...validFiles]);
  };

  const removeFile = (id: string) => {
    setFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const addTag = () => {
    if (!tagInput.trim()) {
      toast.error("Please enter a tag");
      return;
    }
    if (tags.includes(tagInput.trim())) {
      toast.warning("This tag has already been added");
      return;
    }
    setTags([...tags, tagInput.trim()]);
    setTagInput("");
  };

  const removeTag = (tag: string) => {
    setTags(tags.filter((t) => t !== tag));
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      toast.error("Please select files to upload");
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

    setIsUploading(true);

    try {
      // Step 1: Upload files
      const filesToUpload = files.map((f) => f.file);
      const uploadResponses = await knowledgeBaseApi.uploadFiles(
        filesToUpload,
        collectionName
      );

      console.log("Upload responses:", uploadResponses);

      // Check if any uploads failed
      const failedUploads = uploadResponses.filter((r) => r.status === "failed");
      if (failedUploads.length > 0) {
        console.error("Failed uploads:", failedUploads);
        // Show detailed error messages
        failedUploads.forEach((failed) => {
          toast.error(`${failed.filename}: ${failed.message}`);
        });
      }

      // Get unique job IDs from successful uploads
      const jobIds = [...new Set(
        uploadResponses
          .filter((r) => r.status !== "failed")
          .map((r) => r.job_id)
      )];

      if (jobIds.length === 0) {
        throw new Error("All uploads failed. Check error messages above.");
      }

      // Step 2: Start ingestion for each job
      const metadata: DocumentMetadata = {
        system: systemName,
        tags: tags.length > 0 ? tags : undefined,
      };

      for (const jobId of jobIds) {
        await knowledgeBaseApi.startIngestion({
          job_id: jobId,
          collection_name: collectionName,
          additional_metadata: metadata,
        });
      }

      toast.success("Ingestion started! View progress in Manage Documents tab.");
      
      // Clear files and reset form
      setFiles([]);
      
      // Trigger success callback (will switch to manage tab)
      onUploadSuccess?.();

    } catch (error) {
      console.error("Upload error:", error);
      toast.error(error instanceof Error ? error.message : "Upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Metadata Configuration */}
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="collection">Collection Name *</Label>
            <Select value={collectionName} onValueChange={setCollectionName}>
              <SelectTrigger id="collection">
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
            <Select value={systemName} onValueChange={setSystemName}>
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

        <div className="space-y-2">
          <Label htmlFor="tags">Tags</Label>
          <div className="flex gap-2">
            <Input
              id="tags"
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addTag();
                }
              }}
              placeholder="Add tags (press Enter)"
            />
            <Button
              type="button"
              onClick={addTag}
              variant="outline"
              className="border-[#37A533] text-[#37A533] hover:bg-[#37A533] hover:text-white"
            >
              Add
            </Button>
          </div>
          {tags.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-2">
              {tags.map((tag) => (
                <Badge
                  key={tag}
                  variant="secondary"
                  className="gap-1 bg-[#37A533]/10 text-[#37A533]"
                >
                  {tag}
                  <button
                    onClick={() => removeTag(tag)}
                    className="ml-1 hover:text-[#1E651C]"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </Badge>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* File Drop Zone */}
      <div
        className={`
          relative rounded-lg border-2 border-dashed p-8 transition-colors
          ${
            isDragging
              ? "border-[#37A533] bg-[#37A533]/5"
              : "border-gray-300 hover:border-[#37A533]"
          }
        `}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ALLOWED_TYPES.join(",")}
          onChange={handleFileInput}
          className="hidden"
        />

        <div className="flex flex-col items-center justify-center gap-4">
          <div className="rounded-full bg-[#37A533]/10 p-4">
            <Upload className="h-8 w-8 text-[#37A533]" />
          </div>

          <div className="text-center">
            <p className="text-sm font-medium text-[#111613]">
              Drag and drop files here, or click to browse
            </p>
            <p className="text-xs text-muted-foreground mt-1">
              Supports: PDF, DOCX, PPTX, Markdown (max 50MB per file)
            </p>
          </div>

          <Button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            variant="outline"
            className="border-[#37A533] text-[#37A533] hover:bg-[#37A533] hover:text-white"
          >
            Select Files
          </Button>
        </div>
      </div>

      {/* Selected Files List */}
      {files.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-medium text-[#111613]">
              Selected Files ({files.length})
            </h3>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setFiles([])}
              disabled={isUploading}
            >
              Clear All
            </Button>
          </div>

          <div className="space-y-2">
            {files.map((fileItem) => (
              <div
                key={fileItem.id}
                className="flex items-center gap-3 rounded-lg border border-gray-200 bg-white p-3"
              >
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-[#111613] truncate">
                    {fileItem.file.name}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {(fileItem.file.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                </div>

                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => removeFile(fileItem.id)}
                  disabled={isUploading}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            ))}
          </div>

          <Button
            onClick={handleUpload}
            disabled={isUploading || files.length === 0}
            className="w-full bg-[#37A533] hover:bg-[#1E651C] text-white"
          >
            {isUploading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Uploading & Processing...
              </>
            ) : (
              <>
                <Upload className="mr-2 h-4 w-4" />
                Upload & Process ({files.length} file{files.length !== 1 ? "s" : ""})
              </>
            )}
          </Button>
        </div>
      )}
    </div>
  );
}
