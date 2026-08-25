import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface MarkdownMessageProps {
  content: string;
  className?: string;
}

export const MarkdownMessage: React.FC<MarkdownMessageProps> = ({ content, className = "" }) => {
  return (
    <div className={`max-w-none ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => <h1 className="text-sm font-bold text-cyan-300 uppercase tracking-wide mb-2 mt-1">{children}</h1>,
          h2: ({ children }) => <h2 className="text-sm font-bold text-cyan-300 uppercase tracking-wide mb-1.5 mt-2">{children}</h2>,
          h3: ({ children }) => <h3 className="text-sm font-semibold text-slate-200 mb-1 mt-2">{children}</h3>,
          p: ({ children }) => <p className="text-sm text-slate-200 leading-relaxed mb-2">{children}</p>,
          ul: ({ children }) => <ul className="space-y-1.5 mb-2">{children}</ul>,
          ol: ({ children }) => <ol className="space-y-1.5 mb-2 text-slate-200 text-sm pl-4 list-decimal">{children}</ol>,
          li: ({ children }) => (
            <li className="text-sm text-slate-200 flex items-start gap-2">
              <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-cyan-400 shrink-0" />
              <span className="flex-1">{children}</span>
            </li>
          ),
          strong: ({ children }) => <strong className="font-bold text-white">{children}</strong>,
          em: ({ children }) => <em className="italic text-slate-300">{children}</em>,
          code: ({ children, className: cls }) => {
            const isBlock = cls?.includes("language-");
            if (isBlock) {
              return (
                <pre className="bg-slate-950 border border-slate-800 rounded-lg p-3 overflow-x-auto mb-2">
                  <code className="text-xs text-emerald-300 font-mono">{children}</code>
                </pre>
              );
            }
            return <code className="bg-slate-900 text-cyan-300 font-mono text-xs px-1.5 py-0.5 rounded">{children}</code>;
          },
          blockquote: ({ children }) => <blockquote className="border-l-2 border-cyan-500/50 pl-3 italic text-slate-400 text-sm mb-2">{children}</blockquote>,
          hr: () => <hr className="border-slate-800 my-3" />,
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noreferrer" className="text-cyan-400 underline hover:text-cyan-300">{children}</a>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
};
