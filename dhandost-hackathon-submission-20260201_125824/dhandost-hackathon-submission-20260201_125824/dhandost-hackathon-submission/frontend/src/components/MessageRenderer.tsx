import { useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import rehypeSanitize from 'rehype-sanitize';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  AreaChart,
  Area,
} from 'recharts';
import { Mermaid } from './Mermaid';
import { Tool, type ToolPart } from './Tool';
import { Source, SourceGroup } from './Source';
import type { ToolCall, Source as SourceType } from '../types/chat';
import styles from './MessageRenderer.module.css';

// Chart color palette
const COLORS = [
  '#8b5cf6', // Purple
  '#3b82f6', // Blue
  '#10b981', // Green
  '#f59e0b', // Amber
  '#ef4444', // Red
  '#ec4899', // Pink
  '#06b6d4', // Cyan
  '#f97316', // Orange
];

interface ChartData {
  type: 'line' | 'bar' | 'pie' | 'area';
  data: any[];
  title?: string;
  xKey?: string;
  yKeys?: string[];
  nameKey?: string;
  valueKey?: string;
}

// Parse chart data from markdown code blocks
function parseChartData(code: string, language: string): ChartData | null {
  if (language !== 'chart' && language !== 'graph') return null;
  
  try {
    const chartData = JSON.parse(code);
    return chartData;
  } catch {
    return null;
  }
}

// Render chart based on type
function ChartRenderer({ chartData }: { chartData: ChartData }) {
  const { type, data, title, xKey, yKeys, nameKey, valueKey } = chartData;

  const renderChart = () => {
    switch (type) {
      case 'line':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis 
                dataKey={xKey || 'name'} 
                stroke="#6b7280"
                style={{ fontSize: '12px' }}
              />
              <YAxis 
                stroke="#6b7280"
                style={{ fontSize: '12px' }}
              />
              <Tooltip 
                contentStyle={{
                  backgroundColor: '#ffffff',
                  border: '1px solid #e5e7eb',
                  borderRadius: '8px',
                  boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                }}
              />
              <Legend />
              {yKeys?.map((key, index) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={COLORS[index % COLORS.length]}
                  strokeWidth={2}
                  dot={{ fill: COLORS[index % COLORS.length], r: 4 }}
                  activeDot={{ r: 6 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        );

      case 'bar':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis 
                dataKey={xKey || 'name'} 
                stroke="#6b7280"
                style={{ fontSize: '12px' }}
              />
              <YAxis 
                stroke="#6b7280"
                style={{ fontSize: '12px' }}
              />
              <Tooltip 
                contentStyle={{
                  backgroundColor: '#ffffff',
                  border: '1px solid #e5e7eb',
                  borderRadius: '8px',
                  boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                }}
              />
              <Legend />
              {yKeys?.map((key, index) => (
                <Bar
                  key={key}
                  dataKey={key}
                  fill={COLORS[index % COLORS.length]}
                  radius={[8, 8, 0, 0]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        );

      case 'pie':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${((percent || 0) * 100).toFixed(0)}%`}
                outerRadius={100}
                fill="#8884d8"
                dataKey={valueKey || 'value'}
                nameKey={nameKey || 'name'}
              >
                {data.map((_entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip 
                contentStyle={{
                  backgroundColor: '#ffffff',
                  border: '1px solid #e5e7eb',
                  borderRadius: '8px',
                  boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        );

      case 'area':
        return (
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={data}>
              <defs>
                {yKeys?.map((key, index) => (
                  <linearGradient key={key} id={`color${key}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={COLORS[index % COLORS.length]} stopOpacity={0.8}/>
                    <stop offset="95%" stopColor={COLORS[index % COLORS.length]} stopOpacity={0}/>
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis 
                dataKey={xKey || 'name'} 
                stroke="#6b7280"
                style={{ fontSize: '12px' }}
              />
              <YAxis 
                stroke="#6b7280"
                style={{ fontSize: '12px' }}
              />
              <Tooltip 
                contentStyle={{
                  backgroundColor: '#ffffff',
                  border: '1px solid #e5e7eb',
                  borderRadius: '8px',
                  boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                }}
              />
              <Legend />
              {yKeys?.map((key, index) => (
                <Area
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={COLORS[index % COLORS.length]}
                  fillOpacity={1}
                  fill={`url(#color${key})`}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        );

      default:
        return <div>Unsupported chart type: {type}</div>;
    }
  };

  return (
    <div className={styles.chartContainer}>
      {title && <h4 className={styles.chartTitle}>{title}</h4>}
      {renderChart()}
    </div>
  );
}

interface MessageRendererProps {
  content: string;
  toolCalls?: ToolCall[];
  sources?: SourceType[];
}

export function MessageRenderer({ content, toolCalls, sources }: MessageRendererProps) {
  // Parse content for charts
  const processedContent = useMemo(() => {
    return content;
  }, [content]);

  // Convert ToolCall to ToolPart for the Tool component
  const convertToToolPart = (toolCall: ToolCall): ToolPart => {
    return {
      type: toolCall.toolName,
      state: toolCall.state,
      input: toolCall.input,
      output: toolCall.output,
      toolCallId: toolCall.toolCallId,
      toolName: toolCall.toolName,
      errorText: toolCall.errorText,
    };
  };

  return (
    <div className={styles.messageRenderer}>
      {/* Display tool calls before content */}
      {toolCalls && toolCalls.length > 0 && (
        <div className={styles.toolCallsSection}>
          {toolCalls.map((toolCall) => (
            <Tool 
              key={toolCall.toolCallId} 
              toolPart={convertToToolPart(toolCall)}
              defaultOpen={toolCall.state === 'error'}
            />
          ))}
        </div>
      )}

      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw, rehypeSanitize]}
        components={{
          // Custom heading styles
          h1: ({ node, ...props }) => <h1 className={styles.h1} {...props} />,
          h2: ({ node, ...props }) => <h2 className={styles.h2} {...props} />,
          h3: ({ node, ...props }) => <h3 className={styles.h3} {...props} />,
          h4: ({ node, ...props }) => <h4 className={styles.h4} {...props} />,
          
          // Custom paragraph
          p: ({ node, ...props }) => <p className={styles.paragraph} {...props} />,
          
          // Custom lists
          ul: ({ node, ...props }) => <ul className={styles.unorderedList} {...props} />,
          ol: ({ node, ...props }) => <ol className={styles.orderedList} {...props} />,
          li: ({ node, ...props }) => <li className={styles.listItem} {...props} />,
          
          // Custom code blocks
          code: ({ node, className, children, ...props }: any) => {
            const match = /language-(\w+)/.exec(className || '');
            const language = match ? match[1] : '';
            const codeString = String(children).replace(/\n$/, '');
            
            // Check if it's a mermaid diagram
            if (language === 'mermaid') {
              return <Mermaid chart={codeString} />;
            }
            
            // Check if it's a chart
            const chartData = parseChartData(codeString, language);
            if (chartData) {
              return <ChartRenderer chartData={chartData} />;
            }
            
            // Check if inline code (has no className or is short)
            const isInline = !className || codeString.length < 50;
            
            // Regular code block
            if (!isInline && className) {
              return (
                <div className={styles.codeBlock}>
                  {language && <span className={styles.codeLanguage}>{language}</span>}
                  <pre>
                    <code className={className} {...props}>
                      {children}
                    </code>
                  </pre>
                </div>
              );
            }
            
            // Inline code
            return <code className={styles.inlineCode} {...props}>{children}</code>;
          },
          
          // Custom table
          table: ({ node, ...props }) => (
            <div className={styles.tableWrapper}>
              <table className={styles.table} {...props} />
            </div>
          ),
          thead: ({ node, ...props }) => <thead className={styles.thead} {...props} />,
          tbody: ({ node, ...props }) => <tbody className={styles.tbody} {...props} />,
          tr: ({ node, ...props }) => <tr className={styles.tr} {...props} />,
          th: ({ node, ...props }) => <th className={styles.th} {...props} />,
          td: ({ node, ...props }) => <td className={styles.td} {...props} />,
          
          // Custom blockquote
          blockquote: ({ node, ...props }) => (
            <blockquote className={styles.blockquote} {...props} />
          ),
          
          // Custom links
          a: ({ node, ...props }) => (
            <a className={styles.link} target="_blank" rel="noopener noreferrer" {...props} />
          ),
          
          // Custom images (for charts from code interpreter)
          img: ({ node, ...props }) => (
            <img className={styles.chartImage} {...props} alt={props.alt || 'Chart'} />
          ),
          
          // Custom horizontal rule
          hr: ({ node, ...props }) => <hr className={styles.hr} {...props} />,
          
          // Custom strong/bold
          strong: ({ node, ...props }) => <strong className={styles.strong} {...props} />,
          
          // Custom emphasis/italic
          em: ({ node, ...props }) => <em className={styles.em} {...props} />,
        }}
      >
        {processedContent}
      </ReactMarkdown>

      {/* Display sources after content */}
      {sources && sources.length > 0 && (
        <SourceGroup className={styles.sourcesSection}>
          {sources.map((source, index) => (
            <Source 
              key={index}
              href={source.url}
              title={source.title}
              description={source.description}
              showFavicon={true}
            />
          ))}
        </SourceGroup>
      )}
    </div>
  );
}
