import { useState } from 'react';
import { ChevronDown, ChevronRight, Loader2, CheckCircle2, AlertCircle, Wrench } from 'lucide-react';
import styles from './Tool.module.css';

export interface ToolPart {
  type?: string;
  state: 'input-streaming' | 'input-available' | 'running' | 'output-available' | 'completed' | 'error';
  input?: Record<string, unknown>;
  output?: Record<string, unknown> | string;
  toolCallId?: string;
  toolName?: string;
  errorText?: string;
}

interface ToolProps {
  toolPart: ToolPart;
  defaultOpen?: boolean;
  className?: string;
}

export function Tool({ toolPart, defaultOpen = false, className = '' }: ToolProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  
  const getStateIcon = () => {
    switch (toolPart.state) {
      case 'running':
      case 'input-streaming':
        return <Loader2 size={16} className={styles.iconSpinning} />;
      case 'completed':
      case 'output-available':
        return <CheckCircle2 size={16} className={styles.iconSuccess} />;
      case 'error':
        return <AlertCircle size={16} className={styles.iconError} />;
      default:
        return <Wrench size={16} className={styles.iconDefault} />;
    }
  };

  const getStateLabel = () => {
    switch (toolPart.state) {
      case 'running':
      case 'input-streaming':
        return 'Running';
      case 'completed':
      case 'output-available':
        return 'Completed';
      case 'error':
        return 'Error';
      default:
        return 'Pending';
    }
  };

  const getStateBadgeClass = () => {
    switch (toolPart.state) {
      case 'running':
      case 'input-streaming':
        return styles.badgeRunning;
      case 'completed':
      case 'output-available':
        return styles.badgeSuccess;
      case 'error':
        return styles.badgeError;
      default:
        return styles.badgeDefault;
    }
  };

  const formatJson = (data: unknown) => {
    if (typeof data === 'string') return data;
    return JSON.stringify(data, null, 2);
  };

  const toolName = toolPart.toolName || toolPart.type || 'Tool';

  return (
    <div className={`${styles.toolContainer} ${className}`}>
      <button
        className={styles.toolHeader}
        onClick={() => setIsOpen(!isOpen)}
        aria-expanded={isOpen}
      >
        <div className={styles.toolHeaderLeft}>
          <span className={styles.chevron}>
            {isOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
          </span>
          <Wrench size={16} className={styles.toolIcon} />
          <span className={styles.toolName}>{toolName}</span>
        </div>
        <div className={styles.toolHeaderRight}>
          <span className={`${styles.stateBadge} ${getStateBadgeClass()}`}>
            {getStateIcon()}
            <span>{getStateLabel()}</span>
          </span>
        </div>
      </button>

      {isOpen && (
        <div className={styles.toolContent}>
          {toolPart.input && Object.keys(toolPart.input).length > 0 && (
            <div className={styles.toolSection}>
              <h4 className={styles.sectionTitle}>Input</h4>
              <pre className={styles.codeBlock}>
                <code>{formatJson(toolPart.input)}</code>
              </pre>
            </div>
          )}

          {toolPart.output && (
            <div className={styles.toolSection}>
              <h4 className={styles.sectionTitle}>Output</h4>
              <pre className={styles.codeBlock}>
                <code>{formatJson(toolPart.output)}</code>
              </pre>
            </div>
          )}

          {toolPart.errorText && (
            <div className={styles.toolSection}>
              <h4 className={styles.sectionTitle}>Error</h4>
              <div className={styles.errorMessage}>
                <AlertCircle size={16} />
                <span>{toolPart.errorText}</span>
              </div>
            </div>
          )}

          {toolPart.toolCallId && (
            <div className={styles.toolMetadata}>
              <span className={styles.metadataLabel}>Tool Call ID:</span>
              <code className={styles.metadataValue}>{toolPart.toolCallId}</code>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
