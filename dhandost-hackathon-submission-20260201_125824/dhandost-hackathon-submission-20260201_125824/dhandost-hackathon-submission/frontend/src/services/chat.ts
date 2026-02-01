/**
 * Chat Service - Connects to DhanDost Financial Assistant Agent
 */

export interface ToolCall {
  toolCallId: string;
  toolName: string;
  input: Record<string, unknown>;
  output?: Record<string, unknown> | string;
  state: 'input-streaming' | 'input-available' | 'running' | 'output-available' | 'completed' | 'error';
  errorText?: string;
}

export interface Source {
  title: string;
  url: string;
  description?: string;
  favicon?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  isStreaming?: boolean;
  toolCalls?: ToolCall[];
  sources?: Source[];
}

export interface ChatSession {
  id: string;
  messages: ChatMessage[];
  createdAt: Date;
  title?: string;
}

// Agent configuration - CloudFront proxy to AgentCore (solves CORS)
const AGENT_ENDPOINT = import.meta.env.VITE_AGENT_ENDPOINT || 'https://d3jv7xajn8c39k.cloudfront.net/invocations';

// Generate unique IDs
function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

// API configuration
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Helper to get auth headers
async function getAuthHeaders(): Promise<Record<string, string>> {
  const { fetchAuthSession } = await import('aws-amplify/auth');
  try {
    const session = await fetchAuthSession();
    const idToken = session.tokens?.idToken?.toString();
    if (idToken) {
      return {
        'Authorization': `Bearer ${idToken}`,
        'Content-Type': 'application/json'
      };
    }
  } catch (error) {
    console.error('Error getting auth headers:', error);
  }
  return { 'Content-Type': 'application/json' };
}

// Session storage - now uses API instead of localStorage
let activeSessionId: string | null = null;

export async function getSessions(): Promise<ChatSession[]> {
  try {
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/chat/sessions`, { headers });
    
    if (!response.ok) {
      throw new Error(`Failed to fetch sessions: ${response.status}`);
    }
    
    const data = await response.json();
    const sessions = data.data || [];
    
    return sessions.map((s: any) => ({
      id: s.session_id,
      title: s.title,
      messages: [], // Messages loaded separately
      createdAt: new Date(s.created_at),
    }));
  } catch (e) {
    console.error('Error loading sessions:', e);
    return [];
  }
}

export async function getSessionMessages(sessionId: string): Promise<ChatMessage[]> {
  try {
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/chat/sessions/${sessionId}/messages`, { headers });
    
    if (!response.ok) {
      throw new Error(`Failed to fetch messages: ${response.status}`);
    }
    
    const data = await response.json();
    const messages = data.data || [];
    
    return messages.map((m: any) => ({
      id: m.message_id,
      role: m.role,
      content: m.content,
      timestamp: new Date(m.timestamp),
      toolCalls: m.tool_calls || [],
      sources: m.sources || [],
    }));
  } catch (e) {
    console.error('Error loading messages:', e);
    return [];
  }
}

export function getActiveSessionId(): string | null {
  return activeSessionId;
}

export function setActiveSessionId(id: string): void {
  activeSessionId = id;
}

export async function createSession(title?: string): Promise<ChatSession> {
  try {
    const headers = await getAuthHeaders();
    const response = await fetch(`${API_BASE_URL}/chat/sessions`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ title: title || 'New Chat' }),
    });
    
    if (!response.ok) {
      throw new Error(`Failed to create session: ${response.status}`);
    }
    
    const data = await response.json();
    const sessionData = data.data;
    
    const session: ChatSession = {
      id: sessionData.session_id,
      title: sessionData.title,
      messages: [],
      createdAt: new Date(sessionData.created_at),
    };
    
    setActiveSessionId(session.id);
    return session;
  } catch (error) {
    console.error('Error creating session:', error);
    // Fallback to local session if API fails
    const session: ChatSession = {
      id: generateId(),
      messages: [],
      createdAt: new Date(),
      title: title || 'New Chat',
    };
    setActiveSessionId(session.id);
    return session;
  }
}

export async function deleteSession(id: string): Promise<void> {
  try {
    const headers = await getAuthHeaders();
    await fetch(`${API_BASE_URL}/chat/sessions/${id}`, {
      method: 'DELETE',
      headers,
    });
    
    if (getActiveSessionId() === id) {
      const sessions = await getSessions();
      if (sessions.length > 0) {
        setActiveSessionId(sessions[0].id);
      } else {
        activeSessionId = null;
      }
    }
  } catch (e) {
    console.error('Error deleting session:', e);
  }
}

export async function addMessageToSession(sessionId: string, message: ChatMessage): Promise<void> {
  try {
    const headers = await getAuthHeaders();
    await fetch(`${API_BASE_URL}/chat/sessions/${sessionId}/messages`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        role: message.role,
        content: message.content,
        tool_calls: message.toolCalls || [],
        sources: message.sources || [],
      }),
    });
  } catch (e) {
    console.error('Error adding message:', e);
  }
}

// Deprecated - kept for backwards compatibility
export function saveSessions(_sessions: ChatSession[]): void {
  console.warn('saveSessions is deprecated - sessions are now stored in DynamoDB');
}

export function updateSessionMessages(_sessionId: string, _messages: ChatMessage[]): void {
  console.warn('updateSessionMessages is deprecated - use addMessageToSession instead');
}

export function createUserMessage(content: string): ChatMessage {
  return {
    id: generateId(),
    role: 'user',
    content,
    timestamp: new Date(),
  };
}

export function createAssistantMessage(content: string = '', isStreaming = false): ChatMessage {
  return {
    id: generateId(),
    role: 'assistant',
    content,
    timestamp: new Date(),
    isStreaming,
  };
}

/**
 * Send a message to the agent via CloudFront proxy
 * Handles streaming responses from AgentCore Runtime with tool call metadata
 * 
 * @param prompt - The user's message
 * @param onChunk - Callback for each streamed text chunk
 * @param onComplete - Callback when streaming completes
 * @param onError - Callback for errors
 * @param authData - Authentication data containing tokens for different services:
 *   - idToken: Used for AgentCore Runtime (validates 'aud' claim)
 *   - mcpToken: Used for MCP Gateway (validates 'client_id' claim via allowedClients)
 * @param onToolEvent - Optional callback for tool call events
 */
export async function sendMessage(
  prompt: string,
  onChunk: (chunk: string) => void,
  onComplete: () => void,
  onError: (error: Error) => void,
  authData?: {
    userId: string;
    idToken: string;      // ID token for AgentCore Runtime (has 'aud' claim)
    mcpToken: string;     // Access token for MCP Gateway (has 'client_id' claim)
    sessionId?: string;
  },
  onToolEvent?: (toolEvent: ToolCall) => void
): Promise<void> {
  try {
    // Build payload with user context for multi-tenant isolation
    const payload: Record<string, string> = {
      prompt,
    };
    
    if (authData?.userId) {
      payload.user_id = authData.userId;
    }
    // Pass the access token for MCP Gateway - Gateway validates 'client_id' claim
    // which is only present in access tokens, not ID tokens
    if (authData?.mcpToken) {
      payload.mcp_token = authData.mcpToken;
    }
    if (authData?.sessionId) {
      payload.session_id = authData.sessionId;
    }
    
    // Build headers - Authorization uses ID token for AgentCore Runtime
    // AgentCore Runtime validates the 'aud' claim which is in the ID token
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    
    if (authData?.idToken) {
      headers['Authorization'] = `Bearer ${authData.idToken}`;
    }
    
    const response = await fetch(AGENT_ENDPOINT, {
      method: 'POST',
      headers,
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errorText = await response.text();
      // Handle common errors
      if (response.status === 403 || errorText.includes('Missing Authentication')) {
        throw new Error('Authentication required. Please sign in again.');
      }
      throw new Error(`HTTP error! status: ${response.status} - ${errorText}`);
    }

    // Handle streaming response from AgentCore
    // AgentCore Runtime streams JSON-encoded string chunks where each chunk is CUMULATIVE
    // (contains the full response so far, not just the delta)
    const reader = response.body?.getReader();
    
    if (!reader) {
      throw new Error('No response body');
    }

    const decoder = new TextDecoder();
    let lastContent = '';
    let buffer = '';
    
    // Track tool calls for this message
    const toolCallsMap = new Map<string, ToolCall>();

    while (true) {
      const { done, value } = await reader.read();
      
      if (done) {
        onComplete();
        break;
      }

      const chunk = decoder.decode(value, { stream: true });
      buffer += chunk;
      
      // Check for tool events: __TOOL_EVENT__:{...}__END__
      let toolEventMatch;
      const toolEventRegex = /__TOOL_EVENT__:(\{[^}]+\})__END__/g;
      
      while ((toolEventMatch = toolEventRegex.exec(buffer)) !== null) {
        try {
          const toolEventJson = toolEventMatch[1];
          const toolEvent = JSON.parse(toolEventJson);
          
          if (toolEvent.type === 'tool_call') {
            // New tool call starting
            const toolCall: ToolCall = {
              toolCallId: toolEvent.toolCallId,
              toolName: toolEvent.toolName,
              input: toolEvent.input || {},
              state: 'running',
            };
            toolCallsMap.set(toolEvent.toolCallId, toolCall);
            
            if (onToolEvent) {
              onToolEvent(toolCall);
            }
          } else if (toolEvent.type === 'tool_result') {
            // Tool call completed
            const existingToolCall = toolCallsMap.get(toolEvent.toolCallId);
            if (existingToolCall) {
              existingToolCall.output = toolEvent.output;
              existingToolCall.state = toolEvent.state === 'completed' ? 'completed' : 'error';
              existingToolCall.errorText = toolEvent.errorText;
              
              if (onToolEvent) {
                onToolEvent(existingToolCall);
              }
            }
          }
          
          // Remove the tool event from buffer
          buffer = buffer.replace(toolEventMatch[0], '');
        } catch (e) {
          console.error('Failed to parse tool event:', e);
        }
      }
      
      // AgentCore sends JSON-encoded string chunks
      // Each chunk is CUMULATIVE - contains full response so far
      // Parse all complete JSON strings and use the LAST one as current content
      let startIdx = 0;
      let latestParsed = '';
      
      while (startIdx < buffer.length) {
        // Find the start of a JSON string (starts with ")
        const jsonStart = buffer.indexOf('"', startIdx);
        if (jsonStart === -1) break;
        
        // Try to parse a complete JSON string
        let escaped = false;
        let endIdx = -1;
        
        for (let i = jsonStart + 1; i < buffer.length; i++) {
          const char = buffer[i];
          
          if (escaped) {
            escaped = false;
            continue;
          }
          
          if (char === '\\') {
            escaped = true;
            continue;
          }
          
          if (char === '"') {
            endIdx = i;
            break;
          }
        }
        
        if (endIdx > jsonStart) {
          // Found a complete JSON string
          const jsonStr = buffer.substring(jsonStart, endIdx + 1);
          try {
            const parsed = JSON.parse(jsonStr);
            if (typeof parsed === 'string' && parsed.length > 0) {
              latestParsed = parsed;
            }
          } catch {
            // Not a valid JSON string, skip
          }
          startIdx = endIdx + 1;
        } else {
          // Incomplete JSON string, wait for more data
          break;
        }
      }
      
      // Keep unprocessed data in buffer
      buffer = buffer.substring(startIdx);
      
      // Only update if we got new content (cumulative, so each chunk replaces previous)
      if (latestParsed && latestParsed !== lastContent) {
        lastContent = latestParsed;
        onChunk(lastContent);
      }
    }
  } catch (error) {
    console.error('Agent call error:', error);
    onError(error instanceof Error ? error : new Error(String(error)));
  }
}

/**
 * Send message to agent (non-streaming fallback)
 */
export async function sendMessageSync(prompt: string): Promise<string> {
  try {
    const response = await fetch(AGENT_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ prompt }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const text = await response.text();
    return text;
  } catch (error) {
    console.error('Error sending message:', error);
    throw error;
  }
}

// Suggested prompts for new users
export const SUGGESTED_PROMPTS = [
  {
    title: 'Track a purchase',
    prompt: 'I just spent ₹500 at Big Bazaar for groceries',
    icon: '🛒',
  },
  {
    title: 'Check my budget',
    prompt: 'How am I doing on my budgets this month?',
    icon: '📊',
  },
  {
    title: 'Analyze spending',
    prompt: 'What are my top spending categories?',
    icon: '🔍',
  },
  {
    title: 'Forecast cash flow',
    prompt: 'Can you predict my balance for the next 30 days?',
    icon: '📈',
  },
  {
    title: 'Split a bill',
    prompt: 'Help me split a ₹3000 dinner bill with 3 friends',
    icon: '👥',
  },
  {
    title: 'Get insights',
    prompt: 'What financial insights do you have for me?',
    icon: '💡',
  },
];
