/**
 * Client Management Page
 * Manages client mappings for agent context detection
 */
import { useState, useEffect, useCallback } from 'react';
import { Plus, Search, Edit2, Trash2, BarChart3, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';

interface Client {
  id: string;
  client_name: string;
  client_alias: string[];
  description: string | null;
  knowledge_base_tags: string[];
  active: boolean;
  conversation_count: number;
  last_interaction_at: string | null;
  created_at: string;
  updated_at: string;
  created_by: string | null;
}

interface ClientStats {
  client_name: string;
  total_conversations: number;
  total_executions: number;
  last_interaction: string | null;
  avg_response_time_ms: number | null;
}

export default function ClientManagementPage() {
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [showActiveOnly, setShowActiveOnly] = useState(true);
  
  // Dialog states
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [showStatsDialog, setShowStatsDialog] = useState(false);
  const [selectedClient, setSelectedClient] = useState<Client | null>(null);
  const [clientStats, setClientStats] = useState<ClientStats | null>(null);
  
  // Form state
  const [formData, setFormData] = useState({
    client_name: '',
    client_alias: '',
    description: '',
    knowledge_base_tags: '',
    active: true,
  });
  
  // Fetch clients
  const fetchClients = useCallback(async () => {
    setLoading(true);
    try {
      const response = await fetch(
        `http://localhost:8002/api/v1/admin/clients?active_only=${showActiveOnly}`
      );
      if (response.ok) {
        const data = await response.json();
        setClients(data);
      } else {
        throw new Error('Failed to fetch clients');
      }
    } catch {
      toast.error('Failed to fetch client list');
    } finally {
      setLoading(false);
    }
  }, [showActiveOnly]);
  
  useEffect(() => {
    fetchClients();
  }, [fetchClients]);
  
  // Create client
  const handleCreateClient = async () => {
    try {
      const response = await fetch('http://localhost:8002/api/v1/admin/clients/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_name: formData.client_name,
          client_alias: formData.client_alias.split(',').map(s => s.trim()).filter(Boolean),
          description: formData.description || null,
          knowledge_base_tags: formData.knowledge_base_tags.split(',').map(s => s.trim()).filter(Boolean),
          active: formData.active,
        }),
      });
      
      if (response.ok) {
        toast.success('Client created successfully');
        setShowCreateDialog(false);
        resetForm();
        fetchClients();
      } else {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to create client');
      }
    } catch (error: unknown) {
      const errorMessage = error instanceof Error ? error.message : 'Failed to create client';
      toast.error(errorMessage);
    }
  };
  
  // Update client
  const handleUpdateClient = async () => {
    if (!selectedClient) return;
    
    try {
      const response = await fetch(
        `http://localhost:8002/api/v1/admin/clients/${selectedClient.id}`,
        {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            client_alias: formData.client_alias.split(',').map(s => s.trim()).filter(Boolean),
            description: formData.description || null,
            knowledge_base_tags: formData.knowledge_base_tags.split(',').map(s => s.trim()).filter(Boolean),
            active: formData.active,
          }),
        }
      );
      
      if (response.ok) {
        toast.success('Client updated successfully');
        setShowEditDialog(false);
        resetForm();
        fetchClients();
      } else {
        throw new Error('Failed to update client');
      }
    } catch {
      toast.error('Failed to update client');
    }
  };
  
  // Delete client
  const handleDeleteClient = async (clientId: string) => {
    if (!confirm('Are you sure you want to deactivate this client?')) return;
    
    try {
      const response = await fetch(
        `http://localhost:8002/api/v1/admin/clients/${clientId}`,
        { method: 'DELETE' }
      );
      
      if (response.ok || response.status === 204) {
        toast.success('Client deactivated successfully');
        fetchClients();
      } else {
        throw new Error('Failed to delete client');
      }
    } catch {
      toast.error('Failed to delete client');
    }
  };
  
  // Fetch client stats
  const handleShowStats = async (client: Client) => {
    setSelectedClient(client);
    setShowStatsDialog(true);
    
    try {
      const response = await fetch(
        `http://localhost:8002/api/v1/admin/clients/${client.id}/stats`
      );
      if (response.ok) {
        const data = await response.json();
        setClientStats(data);
      }
    } catch {
      toast.error('Failed to fetch client statistics');
    }
  };
  
  // Open edit dialog
  const handleEditClient = (client: Client) => {
    setSelectedClient(client);
    setFormData({
      client_name: client.client_name,
      client_alias: client.client_alias.join(', '),
      description: client.description || '',
      knowledge_base_tags: client.knowledge_base_tags.join(', '),
      active: client.active,
    });
    setShowEditDialog(true);
  };
  
  const resetForm = () => {
    setFormData({
      client_name: '',
      client_alias: '',
      description: '',
      knowledge_base_tags: '',
      active: true,
    });
    setSelectedClient(null);
  };
  
  // Filter clients by search
  const filteredClients = clients.filter(client =>
    client.client_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    client.description?.toLowerCase().includes(searchQuery.toLowerCase())
  );
  
  return (
    <div className="container mx-auto py-6 space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">Client Management</h1>
          <p className="text-muted-foreground mt-1">
            Manage client mappings for agent context detection
          </p>
        </div>
        <Button onClick={() => setShowCreateDialog(true)}>
          <Plus className="mr-2 h-4 w-4" />
          Add Client
        </Button>
      </div>
      
      {/* Search and filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search clients..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-9"
                />
              </div>
            </div>
            <Button
              variant={showActiveOnly ? 'default' : 'outline'}
              onClick={() => setShowActiveOnly(!showActiveOnly)}
            >
              {showActiveOnly ? 'Active Only' : 'Show All'}
            </Button>
            <Button variant="outline" onClick={fetchClients}>
              <RefreshCw className="mr-2 h-4 w-4" />
              Refresh
            </Button>
          </div>
        </CardContent>
      </Card>
      
      {/* Clients table */}
      <Card>
        <CardHeader>
          <CardTitle>Clients ({filteredClients.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">Loading...</div>
          ) : filteredClients.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              No clients found
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Client Name</TableHead>
                  <TableHead>Aliases</TableHead>
                  <TableHead>Tags</TableHead>
                  <TableHead>Conversations</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredClients.map((client) => (
                  <TableRow key={client.id}>
                    <TableCell className="font-medium">
                      {client.client_name}
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {client.client_alias.map((alias, idx) => (
                          <Badge key={idx} variant="secondary" className="text-xs">
                            {alias}
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {client.knowledge_base_tags.map((tag, idx) => (
                          <Badge key={idx} variant="outline" className="text-xs">
                            {tag}
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>{client.conversation_count}</TableCell>
                    <TableCell>
                      <Badge variant={client.active ? 'default' : 'secondary'}>
                        {client.active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleShowStats(client)}
                        >
                          <BarChart3 className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleEditClient(client)}
                        >
                          <Edit2 className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleDeleteClient(client.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
      
      {/* Create Dialog */}
      <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Add New Client</DialogTitle>
            <DialogDescription>
              Create a new client mapping for agent context detection
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label htmlFor="client_name">Client Name *</Label>
              <Input
                id="client_name"
                value={formData.client_name}
                onChange={(e) =>
                  setFormData({ ...formData, client_name: e.target.value })
                }
                placeholder="Acme Corp"
              />
            </div>
            <div>
              <Label htmlFor="client_alias">Aliases (comma-separated)</Label>
              <Input
                id="client_alias"
                value={formData.client_alias}
                onChange={(e) =>
                  setFormData({ ...formData, client_alias: e.target.value })
                }
                placeholder="Acme, Acme Corporation, Acme Inc"
              />
            </div>
            <div>
              <Label htmlFor="description">Description</Label>
              <Input
                id="description"
                value={formData.description}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setFormData({ ...formData, description: e.target.value })
                }
                placeholder="Client description..."
              />
            </div>
            <div>
              <Label htmlFor="knowledge_base_tags">
                Knowledge Base Tags (comma-separated)
              </Label>
              <Input
                id="knowledge_base_tags"
                value={formData.knowledge_base_tags}
                onChange={(e) =>
                  setFormData({ ...formData, knowledge_base_tags: e.target.value })
                }
                placeholder="acme-corp, acme"
              />
              <p className="text-xs text-muted-foreground mt-1">
                These tags must match the 'client' metadata field in uploaded documents
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateClient}>Create Client</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      
      {/* Edit Dialog */}
      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Edit Client</DialogTitle>
            <DialogDescription>
              Update client mapping details
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>Client Name</Label>
              <Input value={formData.client_name} disabled />
            </div>
            <div>
              <Label htmlFor="edit_client_alias">Aliases (comma-separated)</Label>
              <Input
                id="edit_client_alias"
                value={formData.client_alias}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setFormData({ ...formData, client_alias: e.target.value })
                }
              />
            </div>
            <div>
              <Label htmlFor="edit_description">Description</Label>
              <Input
                id="edit_description"
                value={formData.description}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setFormData({ ...formData, description: e.target.value })
                }
              />
            </div>
            <div>
              <Label htmlFor="edit_knowledge_base_tags">
                Knowledge Base Tags (comma-separated)
              </Label>
              <Input
                id="edit_knowledge_base_tags"
                value={formData.knowledge_base_tags}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  setFormData({ ...formData, knowledge_base_tags: e.target.value })
                }
              />
            </div>
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="edit_active"
                checked={formData.active}
                onChange={(e) =>
                  setFormData({ ...formData, active: e.target.checked })
                }
                className="rounded"
              />
              <Label htmlFor="edit_active">Active</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowEditDialog(false)}>
              Cancel
            </Button>
            <Button onClick={handleUpdateClient}>Save Changes</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      
      {/* Stats Dialog */}
      <Dialog open={showStatsDialog} onOpenChange={setShowStatsDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Client Statistics</DialogTitle>
            <DialogDescription>
              Usage statistics for {selectedClient?.client_name}
            </DialogDescription>
          </DialogHeader>
          {clientStats ? (
            <div className="space-y-4">
              <div>
                <Label>Total Conversations</Label>
                <p className="text-2xl font-bold">{clientStats.total_conversations}</p>
              </div>
              <div>
                <Label>Total Executions</Label>
                <p className="text-2xl font-bold">{clientStats.total_executions}</p>
              </div>
              <div>
                <Label>Average Response Time</Label>
                <p className="text-2xl font-bold">
                  {clientStats.avg_response_time_ms
                    ? `${Math.round(clientStats.avg_response_time_ms)}ms`
                    : 'N/A'}
                </p>
              </div>
              <div>
                <Label>Last Interaction</Label>
                <p className="text-sm">
                  {clientStats.last_interaction
                    ? new Date(clientStats.last_interaction).toLocaleString()
                    : 'Never'}
                </p>
              </div>
            </div>
          ) : (
            <div className="text-center py-4">Loading statistics...</div>
          )}
          <DialogFooter>
            <Button onClick={() => setShowStatsDialog(false)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
