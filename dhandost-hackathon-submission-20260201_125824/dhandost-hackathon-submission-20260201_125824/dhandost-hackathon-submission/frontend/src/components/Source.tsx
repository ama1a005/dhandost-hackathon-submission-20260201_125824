import { useState } from 'react';
import { ExternalLink, Globe } from 'lucide-react';
import styles from './Source.module.css';

export interface SourceProps {
  href: string;
  title?: string;
  description?: string;
  label?: string;
  showFavicon?: boolean;
  className?: string;
}

export function Source({ 
  href, 
  title, 
  description, 
  label, 
  showFavicon = true,
  className = '' 
}: SourceProps) {
  const [showPopover, setShowPopover] = useState(false);
  
  const getDomain = (url: string) => {
    try {
      const urlObj = new URL(url);
      return urlObj.hostname.replace('www.', '');
    } catch {
      return 'Unknown';
    }
  };

  const getFaviconUrl = (url: string) => {
    try {
      const urlObj = new URL(url);
      return `https://www.google.com/s2/favicons?domain=${urlObj.hostname}&sz=32`;
    } catch {
      return null;
    }
  };

  const displayLabel = label || getDomain(href);
  const faviconUrl = showFavicon ? getFaviconUrl(href) : null;

  return (
    <span className={`${styles.sourceContainer} ${className}`}>
      <button
        className={styles.sourceTrigger}
        onMouseEnter={() => setShowPopover(true)}
        onMouseLeave={() => setShowPopover(false)}
        onClick={() => window.open(href, '_blank', 'noopener,noreferrer')}
        type="button"
      >
        {showFavicon && faviconUrl ? (
          <img 
            src={faviconUrl} 
            alt="" 
            className={styles.favicon}
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = 'none';
            }}
          />
        ) : (
          <Globe size={14} className={styles.globeIcon} />
        )}
        <span className={styles.sourceLabel}>{displayLabel}</span>
        <ExternalLink size={12} className={styles.externalIcon} />
      </button>

      {showPopover && (title || description) && (
        <div className={styles.sourcePopover}>
          {title && <div className={styles.popoverTitle}>{title}</div>}
          {description && <div className={styles.popoverDescription}>{description}</div>}
          <div className={styles.popoverUrl}>{href}</div>
        </div>
      )}
    </span>
  );
}

export function SourceGroup({ children, className = '' }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`${styles.sourceGroup} ${className}`}>
      <span className={styles.sourceGroupLabel}>Sources:</span>
      <div className={styles.sourceGroupItems}>{children}</div>
    </div>
  );
}
