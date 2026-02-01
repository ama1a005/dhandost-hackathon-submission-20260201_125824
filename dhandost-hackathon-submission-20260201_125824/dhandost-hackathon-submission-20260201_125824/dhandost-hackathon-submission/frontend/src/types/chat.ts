/**
 * Chat-related type definitions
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

export interface ToolEvent {
  type: 'tool_call' | 'tool_result';
  toolCallId: string;
  toolName: string;
  input?: Record<string, unknown>;
  output?: Record<string, unknown> | string;
  state: string;
  errorText?: string;
}
