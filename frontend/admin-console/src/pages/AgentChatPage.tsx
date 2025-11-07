/**
 * Agent Chat Page
 * Interactive UI for testing and communicating with the agent orchestrator
 */
import { useState, useEffect, useRef } from 'react';
import { Send, Bot, User, Loader2, AlertCircle, Target, Building2, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Markdown } from '@/components/ui/markdown';
import { toast } from 'sonner';

interface Message {
  id: string;
  role: 'user' | 'agent';
  content: string;
  timestamp: Date;
  metadata?: {
    client_detected?: string;
    intent?: string;
    execution_time_ms?: number;
    sources?: Array<{
      title?: string;
      content?: string;
      score?: number;
    }>;
  };
}

interface AgentCapabilities {
  capabilities: string[];
  configuration: {
    max_iterations: number;
    timeout_seconds: number;
    memory_limit: number;
    rag_top_k: number;
    rag_score_threshold: number;
  };
  supported_features: Record<string, boolean>;
}

export default function AgentChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [clientContext, setClientContext] = useState('');
  const [capabilities, setCapabilities] = useState<AgentCapabilities | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    loadCapabilities();
  }, []);

  const loadCapabilities = async () => {
    try {
      // Update URL to point to the correct agent orchestrator endpoint
      const agentUrl = import.meta.env.VITE_AGENT_ORCHESTRATOR_URL || 'http://localhost:8002';
      const response = await fetch(`${agentUrl}/api/v1/agent/capabilities`);
      if (response.ok) {
        const data = await response.json();
        setCapabilities(data);
      }
    } catch (error) {
      console.error('Failed to load agent capabilities:', error);
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: inputMessage,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const agentUrl = import.meta.env.VITE_AGENT_ORCHESTRATOR_URL || 'http://localhost:8002';

      const requestBody = {
        message: inputMessage,
        conversation_id: conversationId,
        client_name: clientContext || undefined,
        user_role: 'admin', // Admin users from admin console
      };

      const response = await fetch(`${agentUrl}/api/v1/agent/query`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });

      if (!response.ok) {
        throw new Error('Failed to send message to agent');
      }

      const data = await response.json();

      // Update conversation ID if this is the first message
      if (!conversationId) {
        setConversationId(data.conversation_id);
      }

      const agentMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'agent',
        content: data.message,
        timestamp: new Date(),
        metadata: {
          client_detected: data.client_detected,
          intent: data.intent,
          execution_time_ms: data.execution_time_ms,
          sources: data.sources,
        },
      };

      setMessages((prev) => [...prev, agentMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      toast.error('Failed to send message to agent');
      
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'agent',
        content: 'Sorry, I encountered an error processing your request. Please try again.',
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearConversation = () => {
    setMessages([]);
    setConversationId(null);
    toast.success('Conversation cleared');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Agent Chat</h1>
        <p className="text-muted-foreground mt-2">
          Interact directly with the agent orchestrator for testing and exploration
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Chat Area */}
        <div className="lg:col-span-2">
          <Card className="h-[calc(100vh-16rem)]">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Conversation</CardTitle>
                  {conversationId && (
                    <CardDescription className="mt-1">
                      ID: {conversationId.slice(0, 8)}...
                    </CardDescription>
                  )}
                </div>
                <Button variant="outline" size="sm" onClick={clearConversation}>
                  Clear
                </Button>
              </div>
            </CardHeader>
            <CardContent className="flex flex-col h-[calc(100%-5rem)]">
              {/* Messages Area */}
              <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-2">
                {messages.length === 0 && (
                  <div className="flex flex-col items-center justify-center h-full text-center text-muted-foreground">
                    <Bot className="h-16 w-16 mb-4 opacity-50" />
                    <p className="text-lg font-medium">No messages yet</p>
                    <p className="text-sm">Start a conversation with the agent</p>
                  </div>
                )}

                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`flex gap-3 ${
                      message.role === 'user' ? 'flex-row-reverse' : 'flex-row'
                    }`}
                  >
                    <div
                      className={`flex h-8 w-8 shrink-0 select-none items-center justify-center rounded-md ${
                        message.role === 'user'
                          ? 'bg-primary text-primary-foreground'
                          : 'bg-muted'
                      }`}
                    >
                      {message.role === 'user' ? (
                        <User className="h-4 w-4" />
                      ) : (
                        <Bot className="h-4 w-4" />
                      )}
                    </div>
                    <div
                      className={`flex flex-col gap-2 max-w-[80%] ${
                        message.role === 'user' ? 'items-end' : 'items-start'
                      }`}
                    >
                      <div
                        className={`rounded-lg px-4 py-2 ${
                          message.role === 'user'
                            ? 'bg-primary text-primary-foreground'
                            : 'bg-muted'
                        }`}
                      >
                        {message.role === 'user' ? (
                          <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                        ) : (
                          <Markdown>{message.content}</Markdown>
                        )}
                      </div>
                      <div className="flex items-center gap-2 text-xs text-muted-foreground">
                        <span>{message.timestamp.toLocaleTimeString()}</span>
                        {message.metadata?.execution_time_ms && (
                          <>
                            <span>•</span>
                            <span>{message.metadata.execution_time_ms.toFixed(0)}ms</span>
                          </>
                        )}
                        {message.metadata?.client_detected && (
                          <>
                            <span>•</span>
                            <Badge variant="outline" className="text-xs">
                              <Building2 className="h-3 w-3 mr-1" />
                              {message.metadata.client_detected}
                            </Badge>
                          </>
                        )}
                        {message.metadata?.intent && (
                          <>
                            <span>•</span>
                            <Badge variant="outline" className="text-xs">
                              <Target className="h-3 w-3 mr-1" />
                              {message.metadata.intent}
                            </Badge>
                          </>
                        )}
                      </div>
                      {message.metadata?.sources && message.metadata.sources.length > 0 && (
                        <div className="text-xs text-muted-foreground">
                          <p className="font-medium mb-1">Sources: {message.metadata.sources.length}</p>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {isLoading && (
                  <div className="flex gap-3">
                    <div className="flex h-8 w-8 shrink-0 select-none items-center justify-center rounded-md bg-muted">
                      <Bot className="h-4 w-4" />
                    </div>
                    <div className="flex items-center gap-2 rounded-lg bg-muted px-4 py-2">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span className="text-sm text-muted-foreground">Agent is thinking...</span>
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>

              {/* Input Area */}
              <div className="flex gap-2">
                <Input
                  placeholder="Type your message..."
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyPress={handleKeyPress}
                  disabled={isLoading}
                  className="flex-1"
                />
                <Button onClick={sendMessage} disabled={isLoading || !inputMessage.trim()}>
                  {isLoading ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar - Settings & Info */}
        <div className="space-y-6">
          {/* Context Settings */}
          <Card>
            <CardHeader>
              <CardTitle>Context Settings</CardTitle>
              <CardDescription>Configure conversation context</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Client Context</label>
                <Input
                  placeholder="e.g., Acme Corp"
                  value={clientContext}
                  onChange={(e) => setClientContext(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">
                  Specify a client name to provide context to the agent
                </p>
              </div>
            </CardContent>
          </Card>

          {/* Agent Capabilities */}
          {capabilities && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-5 w-5" />
                  Agent Capabilities
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <p className="text-sm font-medium mb-2">Features</p>
                  <div className="flex flex-wrap gap-2">
                    {capabilities.capabilities.map((cap) => (
                      <Badge key={cap} variant="secondary">
                        {cap.replace(/_/g, ' ')}
                      </Badge>
                    ))}
                  </div>
                </div>
                <Separator />
                <div>
                  <p className="text-sm font-medium mb-2">Configuration</p>
                  <div className="space-y-1 text-xs text-muted-foreground">
                    <div className="flex justify-between">
                      <span>Max Iterations:</span>
                      <span className="font-mono">{capabilities.configuration.max_iterations}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Timeout:</span>
                      <span className="font-mono">{capabilities.configuration.timeout_seconds}s</span>
                    </div>
                    <div className="flex justify-between">
                      <span>RAG Top K:</span>
                      <span className="font-mono">{capabilities.configuration.rag_top_k}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>RAG Threshold:</span>
                      <span className="font-mono">{capabilities.configuration.rag_score_threshold}</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Quick Tips */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5" />
                Tips
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li>• Messages are processed through the full agent pipeline</li>
                <li>• Client context helps the agent understand your domain</li>
                <li>• Conversations maintain context across messages</li>
                <li>• Check metadata for execution details</li>
              </ul>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
