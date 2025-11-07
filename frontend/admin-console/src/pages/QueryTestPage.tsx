import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { knowledgeBaseApi } from "../lib/api";
import { Loader2, Search, Zap, Clock, Database } from "lucide-react";

interface QueryResult {
  id: string;
  text: string;
  metadata: Record<string, unknown>;
  score: number;
  source: string;
}

interface QueryResponse {
  query: string;
  expanded_queries: string[];
  results: QueryResult[];
  total_results: number;
  processing_time_ms: number;
  cache_hit: boolean;
  search_strategy: string;
}

export default function QueryTestPage() {
  const [query, setQuery] = useState("");
  const [collection, setCollection] = useState("clover_docs");
  const [topK, setTopK] = useState(10);
  const [loading, setLoading] = useState(false);
  const [queryResponse, setQueryResponse] = useState<QueryResponse | null>(null);
  const [error, setError] = useState("");
  const [searchType, setSearchType] = useState<"hybrid" | "simple">("hybrid");

  const handleQuery = async () => {
    if (!query.trim()) {
      setError("Please enter a query");
      return;
    }

    setLoading(true);
    setError("");
    setQueryResponse(null);

    try {
      const request = {
        query: query.trim(),
        collection_name: collection,
        top_k: topK,
      };

      const response =
        searchType === "hybrid"
          ? await knowledgeBaseApi.query(request)
          : await knowledgeBaseApi.simpleQuery(request);

      setQueryResponse(response);
    } catch (err) {
      const error = err as Error;
      setError(error.message || "Failed to query documents");
      console.error("Query error:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !loading) {
      handleQuery();
    }
  };

  return (
    <div className="container mx-auto p-6 space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Query Test Interface</h1>
        <p className="text-muted-foreground mt-2">
          Test the hybrid search pipeline with query expansion, dense + sparse search, RRF fusion, and JINA AI reranking
        </p>
      </div>

      {/* Query Input */}
      <Card>
        <CardHeader>
          <CardTitle>Search Query</CardTitle>
          <CardDescription>
            Enter your query to search the knowledge base
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="query">Query</Label>
            <Input
              id="query"
              placeholder="e.g., How do I configure GL mapping in PeopleNaveeX?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={loading}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="collection">Collection</Label>
              <select
                id="collection"
                className="w-full px-3 py-2 border border-input bg-background rounded-md"
                value={collection}
                onChange={(e) => setCollection(e.target.value)}
                disabled={loading}
              >
                <option value="clover_docs">Clover Docs (v2)</option>
                <option value="pnx_collection">PeopleNaveeX (v1)</option>
                <option value="sap_docs_v1">SAP (v1)</option>
              </select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="topK">Results</Label>
              <Input
                id="topK"
                type="number"
                min={1}
                max={50}
                value={topK}
                onChange={(e) => setTopK(parseInt(e.target.value) || 10)}
                disabled={loading}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="searchType">Search Type</Label>
              <select
                id="searchType"
                className="w-full px-3 py-2 border border-input bg-background rounded-md"
                value={searchType}
                onChange={(e) => setSearchType(e.target.value as "hybrid" | "simple")}
                disabled={loading}
              >
                <option value="hybrid">Hybrid (Full Pipeline)</option>
                <option value="simple">Simple (Dense Only)</option>
              </select>
            </div>
          </div>

          <Button onClick={handleQuery} disabled={loading} className="w-full">
            {loading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Searching...
              </>
            ) : (
              <>
                <Search className="mr-2 h-4 w-4" />
                Search
              </>
            )}
          </Button>

          {error && (
            <div className="p-3 bg-destructive/10 text-destructive rounded-md">
              {error}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Results */}
      {queryResponse && (
        <div className="space-y-4">
          {/* Query Stats */}
          <Card>
            <CardHeader>
              <CardTitle>Query Statistics</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-muted-foreground" />
                  <div>
                    <div className="text-sm text-muted-foreground">Processing Time</div>
                    <div className="font-semibold">{queryResponse.processing_time_ms.toFixed(2)}ms</div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <Database className="h-4 w-4 text-muted-foreground" />
                  <div>
                    <div className="text-sm text-muted-foreground">Results</div>
                    <div className="font-semibold">{queryResponse.total_results}</div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <Zap className="h-4 w-4 text-muted-foreground" />
                  <div>
                    <div className="text-sm text-muted-foreground">Strategy</div>
                    <Badge variant="secondary">{queryResponse.search_strategy}</Badge>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <div>
                    <div className="text-sm text-muted-foreground">Cache</div>
                    <Badge variant={queryResponse.cache_hit ? "default" : "outline"}>
                      {queryResponse.cache_hit ? "HIT" : "MISS"}
                    </Badge>
                  </div>
                </div>
              </div>

              {queryResponse.expanded_queries.length > 0 && (
                <div className="mt-4">
                  <div className="text-sm font-medium mb-2">Expanded Queries:</div>
                  <div className="flex flex-wrap gap-2">
                    {queryResponse.expanded_queries.map((eq, idx) => (
                      <Badge key={idx} variant="outline">
                        {eq}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Search Results */}
          <div className="space-y-3">
            {queryResponse.results.map((result, idx) => (
              <Card key={result.id}>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-muted-foreground">
                          #{idx + 1}
                        </span>
                        <Badge variant="secondary">{result.source}</Badge>
                        <Badge variant="outline">Score: {result.score.toFixed(4)}</Badge>
                      </div>
                      {result.metadata && typeof result.metadata === 'object' && 
                       'source_filename' in result.metadata && 
                       result.metadata.source_filename ? (
                        <p className="text-sm text-muted-foreground mt-1">
                          {String(result.metadata.source_filename)}
                          {'page' in result.metadata && result.metadata.page ? 
                           ` (Page ${String(result.metadata.page)})` : ''}
                        </p>
                      ) : null}
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm whitespace-pre-wrap">{result.text}</p>

                  {/* Metadata */}
                  {result.metadata && Object.keys(result.metadata).length > 0 && (
                    <div className="mt-3 pt-3 border-t">
                      <details className="text-xs">
                        <summary className="cursor-pointer text-muted-foreground hover:text-foreground">
                          View Metadata
                        </summary>
                        <div className="mt-2 space-y-1">
                          {Object.entries(result.metadata).map(([key, value]) => (
                            <div key={key} className="flex gap-2">
                              <span className="font-medium">{key}:</span>
                              <span className="text-muted-foreground">
                                {typeof value === "object"
                                  ? JSON.stringify(value)
                                  : String(value)}
                              </span>
                            </div>
                          ))}
                        </div>
                      </details>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
