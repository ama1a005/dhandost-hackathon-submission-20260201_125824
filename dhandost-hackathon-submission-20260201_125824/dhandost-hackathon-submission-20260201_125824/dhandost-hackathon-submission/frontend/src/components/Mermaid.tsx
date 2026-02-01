import { useEffect, useRef } from 'react';
import mermaid from 'mermaid';

interface MermaidProps {
  chart: string;
}

// Initialize mermaid once with configuration
mermaid.initialize({
  startOnLoad: false,
  theme: 'default',
  securityLevel: 'loose',
  fontFamily: 'arial, sans-serif',
  themeVariables: {
    primaryColor: '#8b5cf6',
    primaryTextColor: '#fff',
    primaryBorderColor: '#7c3aed',
    lineColor: '#6366f1',
    secondaryColor: '#ec4899',
    tertiaryColor: '#10b981',
  },
});

export function Mermaid({ chart }: MermaidProps) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const renderDiagram = async () => {
      if (ref.current && chart) {
        try {
          // Generate unique ID for this diagram
          const id = `mermaid-${Math.random().toString(36).substr(2, 9)}`;
          
          // Render the diagram
          const { svg } = await mermaid.render(id, chart);
          
          // Insert the SVG
          ref.current.innerHTML = svg;
        } catch (error) {
          console.error('Failed to render mermaid diagram:', error);
          ref.current.innerHTML = `
            <div style="color: #ef4444; padding: 1rem; background: #fee2e2; border-radius: 0.5rem;">
              <strong>Failed to render diagram</strong>
              <pre style="margin-top: 0.5rem; font-size: 0.875rem; white-space: pre-wrap;">${chart}</pre>
            </div>
          `;
        }
      }
    };

    renderDiagram();
  }, [chart]);

  return (
    <div 
      ref={ref} 
      style={{
        display: 'flex',
        justifyContent: 'center',
        margin: '1.5rem 0',
        padding: '1.5rem',
        background: 'linear-gradient(to bottom right, #f9fafb, #f3f4f6)',
        borderRadius: '0.75rem',
        border: '1px solid #e5e7eb',
        overflow: 'auto',
        boxShadow: '0 1px 3px 0 rgba(0, 0, 0, 0.1)',
      }}
    />
  );
}
