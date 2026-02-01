import { useState, useRef, useEffect, useCallback } from 'react';
import { Send, Plus, Trash2, MessageCircle, Sparkles, RefreshCw } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  type ChatSession,
  type ToolCall,
  getSessions,
  getSessionMessages,
  createSession,
  deleteSession,
  addMessageToSession,
  getActiveSessionId,
  setActiveSessionId,
  createUserMessage,
  createAssistantMessage,
  sendMessage,
  SUGGESTED_PROMPTS,
} from '../services/chat';
import { MessageRenderer } from '../components/MessageRenderer';
import { Loader } from '../components/Loader';
import styles from './Chat.module.css';

export function Chat() {
  const { user, isAuthenticated, getAuthHeader } = useAuth();
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSession, setActiveSession] = useState<ChatSession | null>(null);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showSidebar] = useState(true);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Load sessions on mount
  useEffect(() => {
    const loadSessions = async () => {
      const loadedSessions = await getSessions();
      setSessions(loadedSessions);
      
      const activeId = getActiveSessionId();
      if (activeId) {
        const session = loadedSessions.find(s => s.id === activeId);
        if (session) {
          // Load messages for active session
          const messages = await getSessionMessages(session.id);
          setActiveSession({ ...session, messages });
        } else if (loadedSessions.length > 0) {
          const messages = await getSessionMessages(loadedSessions[0].id);
          setActiveSession({ ...loadedSessions[0], messages });
          setActiveSessionId(loadedSessions[0].id);
        }
      } else if (loadedSessions.length > 0) {
        const messages = await getSessionMessages(loadedSessions[0].id);
        setActiveSession({ ...loadedSessions[0], messages });
        setActiveSessionId(loadedSessions[0].id);
      }
    };
    
    loadSessions();
  }, []);

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeSession?.messages]);

  // Auto-resize textarea
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInputValue(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 150)}px`;
  }, []);

  const handleNewSession = useCallback(async () => {
    const newSession = await createSession();
    setSessions(prev => [newSession, ...prev]);
    setActiveSession(newSession);
  }, []);

  const handleSelectSession = useCallback(async (session: ChatSession) => {
    // Load messages for selected session
    const messages = await getSessionMessages(session.id);
    setActiveSession({ ...session, messages });
    setActiveSessionId(session.id);
  }, []);

  const handleDeleteSession = useCallback(async (sessionId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    await deleteSession(sessionId);
    
    const updatedSessions = sessions.filter(s => s.id !== sessionId);
    setSessions(updatedSessions);
    
    if (activeSession?.id === sessionId) {
      if (updatedSessions.length > 0) {
        const messages = await getSessionMessages(updatedSessions[0].id);
        setActiveSession({ ...updatedSessions[0], messages });
      } else {
        setActiveSession(null);
      }
    }
  }, [sessions, activeSession]);

  const handleSendMessage = useCallback(async (prompt?: string) => {
    const messageContent = prompt || inputValue.trim();
    if (!messageContent || isLoading) return;

    // Ensure user is authenticated for multi-tenant isolation
    if (!isAuthenticated || !user?.id) {
      console.warn('User not authenticated, cannot send message');
      return;
    }

    // Create session if none exists
    let currentSession = activeSession;
    if (!currentSession) {
      currentSession = await createSession();
      setSessions(prev => [currentSession!, ...prev]);
      setActiveSession(currentSession);
    }

    // Add user message
    const userMessage = createUserMessage(messageContent);
    const assistantMessage = createAssistantMessage('', true);
    
    // Save user message to API
    await addMessageToSession(currentSession.id, userMessage);
    
    const newMessages = [...currentSession.messages, userMessage, assistantMessage];
    
    setActiveSession(prev => prev ? { ...prev, messages: newMessages } : null);
    setInputValue('');
    setIsLoading(true);
    
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
    }

    let accumulatedContent = '';
    const toolCallsMap = new Map<string, ToolCall>();

    // Get auth headers for multi-tenant isolation
    // Two tokens are needed for different services:
    // 1. ID Token (Authorization header) - for AgentCore Runtime (validates 'aud' claim)
    // 2. Access Token (mcp_token in payload) - for MCP Gateway (validates 'client_id' claim)
    const authHeaders = await getAuthHeader();
    const idToken = authHeaders['Authorization']?.replace('Bearer ', '') || '';
    const mcpToken = authHeaders['X-Access-Token'] || '';  // Access token has 'client_id' claim

    await sendMessage(
      messageContent,
      (chunk) => {
        accumulatedContent += chunk;
        setActiveSession(prev => {
          if (!prev) return null;
          const updatedMessages = [...prev.messages];
          const lastMessage = updatedMessages[updatedMessages.length - 1];
          if (lastMessage.role === 'assistant') {
            lastMessage.content = accumulatedContent;
          }
          return { ...prev, messages: updatedMessages };
        });
      },
      async () => {
        setIsLoading(false);
        setActiveSession(prev => {
          if (!prev) return null;
          const updatedMessages = [...prev.messages];
          const lastMessage = updatedMessages[updatedMessages.length - 1];
          if (lastMessage.role === 'assistant') {
            lastMessage.isStreaming = false;
            lastMessage.toolCalls = Array.from(toolCallsMap.values());
            // Save assistant message to API
            addMessageToSession(prev.id, lastMessage);
          }
          return { ...prev, messages: updatedMessages };
        });
      },
      async (error) => {
        setIsLoading(false);
        setActiveSession(prev => {
          if (!prev) return null;
          const updatedMessages = [...prev.messages];
          const lastMessage = updatedMessages[updatedMessages.length - 1];
          if (lastMessage.role === 'assistant') {
            lastMessage.content = `I apologize, but I encountered an error: ${error.message}. Please try again.`;
            lastMessage.isStreaming = false;
            // Save error message to API
            addMessageToSession(prev.id, lastMessage);
          }
          return { ...prev, messages: updatedMessages };
        });
      },
      {
        userId: user.id,
        idToken: idToken,      // ID token for AgentCore Runtime
        mcpToken: mcpToken,    // Access token for MCP Gateway (has client_id claim)
        sessionId: currentSession.id,
      },
      (toolEvent) => {
        // Handle tool call events
        toolCallsMap.set(toolEvent.toolCallId, toolEvent);
        
        setActiveSession(prev => {
          if (!prev) return null;
          const updatedMessages = [...prev.messages];
          const lastMessage = updatedMessages[updatedMessages.length - 1];
          if (lastMessage.role === 'assistant') {
            lastMessage.toolCalls = Array.from(toolCallsMap.values());
          }
          return { ...prev, messages: updatedMessages };
        });
      }
    );
  }, [inputValue, isLoading, activeSession, isAuthenticated, user, getAuthHeader]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  }, [handleSendMessage]);

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString('en-US', { 
      hour: 'numeric', 
      minute: '2-digit',
      hour12: true 
    });
  };

  const formatSessionDate = (date: Date) => {
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    
    if (days === 0) return 'Today';
    if (days === 1) return 'Yesterday';
    if (days < 7) return `${days} days ago`;
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  return (
    <div className={styles.chatContainer}>
      {/* Chat History Sidebar */}
      <aside className={`${styles.historySidebar} ${showSidebar ? styles.sidebarVisible : ''}`}>
        <div className={styles.historyHeader}>
          <h3>Conversations</h3>
          <button 
            className={styles.newChatButton}
            onClick={handleNewSession}
            aria-label="New conversation"
          >
            <Plus size={18} />
            <span>New</span>
          </button>
        </div>
        
        <div className={styles.sessionList}>
          {sessions.length === 0 ? (
            <div className={styles.emptyHistory}>
              <MessageCircle size={24} />
              <p>No conversations yet</p>
            </div>
          ) : (
            sessions.map(session => (
              <div
                key={session.id}
                className={`${styles.sessionItem} ${activeSession?.id === session.id ? styles.sessionActive : ''}`}
                onClick={() => handleSelectSession(session)}
                onKeyDown={(e) => e.key === 'Enter' && handleSelectSession(session)}
                role="button"
                tabIndex={0}
              >
                <div className={styles.sessionContent}>
                  <span className={styles.sessionTitle}>
                    {session.title || 'New conversation'}
                  </span>
                  <span className={styles.sessionDate}>
                    {formatSessionDate(session.createdAt)}
                  </span>
                </div>
                <button
                  className={styles.deleteSession}
                  onClick={(e) => handleDeleteSession(session.id, e)}
                  aria-label="Delete conversation"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className={styles.chatMain}>
        {/* Messages Area */}
        <div className={styles.messagesArea}>
          {(!activeSession || activeSession.messages.length === 0) ? (
            <div className={styles.welcomeScreen}>
              <div className={styles.welcomeContent}>
                <div className={styles.welcomeIcon}>
                  <Sparkles size={32} />
                </div>
                <h2>Hello! I'm DhanDost</h2>
                <p>Your personal financial dost! I can help you track expenses, manage budgets, forecast cash flow, and make smarter financial decisions.</p>
                
                <div className={styles.suggestedPrompts}>
                  <h4>Try asking me:</h4>
                  <div className={styles.promptGrid}>
                    {SUGGESTED_PROMPTS.map((item, index) => (
                      <button
                        key={index}
                        className={styles.promptCard}
                        onClick={() => handleSendMessage(item.prompt)}
                        style={{ '--delay': `${index * 50}ms` } as React.CSSProperties}
                      >
                        <span className={styles.promptIcon}>{item.icon}</span>
                        <div className={styles.promptText}>
                          <span className={styles.promptTitle}>{item.title}</span>
                          <span className={styles.promptExample}>{item.prompt}</span>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className={styles.messagesList}>
              {activeSession.messages.map((message, index) => (
                <div
                  key={message.id}
                  className={`${styles.message} ${styles[message.role]}`}
                  style={{ '--index': index } as React.CSSProperties}
                >
                  {message.role === 'assistant' && (
                    <div className={styles.avatarWrapper}>
                      <div className={styles.assistantAvatar}>
                        <Sparkles size={16} />
                      </div>
                    </div>
                  )}
                  
                  <div className={styles.messageContent}>
                    {message.role === 'assistant' && (
                      <span className={styles.senderName}>DhanDost</span>
                    )}
                    
                    <div className={styles.messageBubble}>
                      {message.isStreaming && !message.content && (!message.toolCalls || message.toolCalls.length === 0) ? (
                        <div className={styles.thinkingIndicator}>
                          <Loader variant="typing" size="sm" />
                          <span>Thinking...</span>
                        </div>
                      ) : (
                        <MessageRenderer 
                          content={message.content}
                          toolCalls={message.toolCalls}
                          sources={message.sources}
                        />
                      )}
                    </div>
                    
                    <span className={styles.messageTime}>
                      {formatTime(message.timestamp)}
                      {message.isStreaming && ' • Typing...'}
                    </span>
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className={styles.inputArea}>
          <div className={styles.inputWrapper}>
            <textarea
              ref={inputRef}
              className={styles.chatInput}
              value={inputValue}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              placeholder="Ask me about your finances..."
              rows={1}
              disabled={isLoading}
            />
            <button
              className={styles.sendButton}
              onClick={() => handleSendMessage()}
              disabled={!inputValue.trim() || isLoading}
              aria-label="Send message"
            >
              {isLoading ? (
                <RefreshCw size={20} className={styles.spinning} />
              ) : (
                <Send size={20} />
              )}
            </button>
          </div>
          <p className={styles.inputHint}>
            Press Enter to send, Shift + Enter for new line
          </p>
        </div>
      </main>
    </div>
  );
}
