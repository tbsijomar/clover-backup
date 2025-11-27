/**
 * PostgreSQL ERD Dialog Component
 * Displays Entity Relationship Diagram for PostgreSQL database tables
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
import { Loader2, Download, Database } from "lucide-react";
import { toast } from "sonner";
import mermaid from "mermaid";
import { dashboardApi } from "@/lib/api";
import type { DatabaseSchemaResponse } from "@/lib/types";

interface PostgreSQLERDDialogProps {
  open: boolean;
  onClose: () => void;
}

interface TableSchema {
  table_name: string;
  columns: Array<{
    column_name: string;
    data_type: string;
    is_nullable: boolean;
    is_primary_key: boolean;
    is_foreign_key: boolean;
  }>;
  foreign_keys: Array<{
    column_name: string;
    referenced_table: string;
    referenced_column: string;
  }>;
}

export function PostgreSQLERDDialog({ open, onClose }: PostgreSQLERDDialogProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [tables, setTables] = useState<TableSchema[]>([]);
  const [mermaidSvg, setMermaidSvg] = useState<string>("");

  useEffect(() => {
    if (open) {
      loadDatabaseSchema();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  const loadDatabaseSchema = async () => {
    setIsLoading(true);
    try {
      // Call the API to get the database schema
      const response: DatabaseSchemaResponse = await dashboardApi.getPostgreSQLSchema();

      // Transform the response to match our TableSchema interface
      const transformedTables: TableSchema[] = response.tables.map(table => ({
        table_name: table.name,
        columns: table.columns.map(column => ({
          column_name: column.name,
          data_type: column.type,
          is_nullable: column.nullable,
          is_primary_key: column.primary_key,
          is_foreign_key: column.foreign_key !== null,
        })),
        foreign_keys: table.columns
          .filter(column => column.foreign_key !== null)
          .map(column => ({
            column_name: column.name,
            referenced_table: column.foreign_key!.table,
            referenced_column: column.foreign_key!.column,
          })),
      }));

      setTables(transformedTables);
      await generateMermaidDiagram(transformedTables);
    } catch (error) {
      console.error("Failed to load database schema:", error);
      toast.error("Failed to load database schema");

      // Fallback to mock data if API fails
      const mockTables: TableSchema[] = [
        {
          table_name: "users",
          columns: [
            { column_name: "id", data_type: "integer", is_nullable: false, is_primary_key: true, is_foreign_key: false },
            { column_name: "email", data_type: "varchar", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "full_name", data_type: "varchar", is_nullable: true, is_primary_key: false, is_foreign_key: false },
            { column_name: "role", data_type: "varchar", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "created_at", data_type: "timestamp", is_nullable: false, is_primary_key: false, is_foreign_key: false },
          ],
          foreign_keys: [],
        },
        {
          table_name: "conversations",
          columns: [
            { column_name: "id", data_type: "integer", is_nullable: false, is_primary_key: true, is_foreign_key: false },
            { column_name: "user_id", data_type: "integer", is_nullable: false, is_primary_key: false, is_foreign_key: true },
            { column_name: "title", data_type: "varchar", is_nullable: true, is_primary_key: false, is_foreign_key: false },
            { column_name: "created_at", data_type: "timestamp", is_nullable: false, is_primary_key: false, is_foreign_key: false },
          ],
          foreign_keys: [
            { column_name: "user_id", referenced_table: "users", referenced_column: "id" },
          ],
        },
        {
          table_name: "messages",
          columns: [
            { column_name: "id", data_type: "integer", is_nullable: false, is_primary_key: true, is_foreign_key: false },
            { column_name: "conversation_id", data_type: "integer", is_nullable: false, is_primary_key: false, is_foreign_key: true },
            { column_name: "content", data_type: "text", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "role", data_type: "varchar", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "created_at", data_type: "timestamp", is_nullable: false, is_primary_key: false, is_foreign_key: false },
          ],
          foreign_keys: [
            { column_name: "conversation_id", referenced_table: "conversations", referenced_column: "id" },
          ],
        },
        {
          table_name: "semantic_memory",
          columns: [
            { column_name: "id", data_type: "integer", is_nullable: false, is_primary_key: true, is_foreign_key: false },
            { column_name: "user_id", data_type: "integer", is_nullable: false, is_primary_key: false, is_foreign_key: true },
            { column_name: "content", data_type: "text", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "embedding", data_type: "vector", is_nullable: true, is_primary_key: false, is_foreign_key: false },
            { column_name: "created_at", data_type: "timestamp", is_nullable: false, is_primary_key: false, is_foreign_key: false },
          ],
          foreign_keys: [
            { column_name: "user_id", referenced_table: "users", referenced_column: "id" },
          ],
        },
        {
          table_name: "episodic_memory",
          columns: [
            { column_name: "id", data_type: "integer", is_nullable: false, is_primary_key: true, is_foreign_key: false },
            { column_name: "user_id", data_type: "integer", is_nullable: false, is_primary_key: false, is_foreign_key: true },
            { column_name: "conversation_id", data_type: "integer", is_nullable: false, is_primary_key: false, is_foreign_key: true },
            { column_name: "summary", data_type: "text", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "created_at", data_type: "timestamp", is_nullable: false, is_primary_key: false, is_foreign_key: false },
          ],
          foreign_keys: [
            { column_name: "user_id", referenced_table: "users", referenced_column: "id" },
            { column_name: "conversation_id", referenced_table: "conversations", referenced_column: "id" },
          ],
        },
        {
          table_name: "documents",
          columns: [
            { column_name: "id", data_type: "uuid", is_nullable: false, is_primary_key: true, is_foreign_key: false },
            { column_name: "filename", data_type: "varchar", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "status", data_type: "varchar", is_nullable: false, is_primary_key: false, is_foreign_key: false },
            { column_name: "collection_name", data_type: "varchar", is_nullable: true, is_primary_key: false, is_foreign_key: false },
            { column_name: "created_at", data_type: "timestamp", is_nullable: false, is_primary_key: false, is_foreign_key: false },
          ],
          foreign_keys: [],
        },
      ];

      setTables(mockTables);
      await generateMermaidDiagram(mockTables);
    } finally {
      setIsLoading(false);
    }
  };

  const generateMermaidDiagram = async (tableSchemas: TableSchema[]) => {
    // Initialize mermaid
    mermaid.initialize({
      startOnLoad: false,
      theme: "default",
      securityLevel: "loose",
    });

    // Generate Mermaid ERD syntax
    let mermaidCode = "erDiagram\n";

    // Add tables and their columns
    tableSchemas.forEach((table) => {
      mermaidCode += `    ${table.table_name} {\n`;
      table.columns.forEach((column) => {
        const pk = column.is_primary_key ? " PK" : "";
        const fk = column.is_foreign_key ? " FK" : "";
        const nullable = column.is_nullable ? "" : " NOT NULL";
        mermaidCode += `        ${column.data_type} ${column.column_name}${pk}${fk}${nullable}\n`;
      });
      mermaidCode += `    }\n`;
    });

    // Add relationships
    tableSchemas.forEach((table) => {
      table.foreign_keys.forEach((fk) => {
        mermaidCode += `    ${fk.referenced_table} ||--o{ ${table.table_name} : "${fk.column_name}"\n`;
      });
    });

    try {
      const { svg } = await mermaid.render("mermaid-erd", mermaidCode);
      setMermaidSvg(svg);
    } catch (error) {
      console.error("Failed to render Mermaid diagram:", error);
      toast.error("Failed to render ERD diagram");
    }
  };

  const downloadDiagram = () => {
    const blob = new Blob([mermaidSvg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "postgresql-erd.svg";
    link.click();
    URL.revokeObjectURL(url);
    toast.success("ERD diagram downloaded");
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-6xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Database className="h-5 w-5 text-[#37A533]" />
            <DialogTitle>PostgreSQL Entity Relationship Diagram</DialogTitle>
          </div>
          <DialogDescription>
            Visualizing database tables and their relationships
          </DialogDescription>
        </DialogHeader>

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-[#37A533]" />
          </div>
        ) : (
          <div className="space-y-4">
            {/* Action buttons */}
            <div className="flex justify-end gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={downloadDiagram}
                disabled={!mermaidSvg}
                className="border-[#37A533] text-[#37A533] hover:bg-[#37A533] hover:text-white"
              >
                <Download className="h-4 w-4 mr-2" />
                Download SVG
              </Button>
            </div>

            {/* ERD Diagram */}
            {mermaidSvg ? (
              <div
                className="border rounded-lg p-4 bg-white overflow-x-auto"
                dangerouslySetInnerHTML={{ __html: mermaidSvg }}
              />
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                No diagram available
              </div>
            )}

            {/* Tables summary */}
            <div className="border-t pt-4">
              <h3 className="text-sm font-medium mb-2">Database Tables ({tables.length})</h3>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                {tables.map((table) => (
                  <div
                    key={table.table_name}
                    className="text-sm px-3 py-2 bg-secondary/20 rounded border border-border"
                  >
                    <span className="font-medium">{table.table_name}</span>
                    <span className="text-muted-foreground ml-2">
                      ({table.columns.length} cols)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
