'use client';

import { Conversation, Message } from '@/lib/api';
import { motion, AnimatePresence } from 'framer-motion';
import { useState } from 'react';

interface ConversationPanelProps {
  conversation: Conversation;
  listingName: string;
  sellerName: string;
}

export default function ConversationPanel({
  conversation,
  listingName,
  sellerName,
}: ConversationPanelProps) {
  const [isExpanded, setIsExpanded] = useState(true);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-lg overflow-hidden shadow-lg backdrop-blur-sm"
    >
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-3 py-2 flex items-center justify-between hover:bg-[var(--bg-tertiary)]/50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <div className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full" />
          <div className="text-left">
            <p className="text-sm font-semibold text-[var(--fg-primary)]">{listingName}</p>
            <p className="text-xs text-[var(--fg-secondary)]">with {sellerName}</p>
          </div>
        </div>
        <motion.svg
          animate={{ rotate: isExpanded ? 180 : 0 }}
          className="w-4 h-4 text-[var(--fg-secondary)]"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </motion.svg>
      </button>

      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0 }}
            animate={{ height: 'auto' }}
            exit={{ height: 0 }}
            className="overflow-hidden"
          >
            <div className="px-3 py-2 space-y-1.5 max-h-40 overflow-y-auto">
              {conversation.messages.length === 0 ? (
                <p className="text-[var(--fg-tertiary)] text-sm text-center py-4">
                  No messages yet...
                </p>
              ) : (
                conversation.messages.map((message, index) => (
                  <MessageBubble 
                    key={message.id} 
                    message={message} 
                    index={index}
                    sellerName={sellerName}
                  />
                ))
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

function MessageBubble({ 
  message, 
  index, 
  sellerName 
}: { 
  message: Message; 
  index: number;
  sellerName: string;
}) {
  const isAgent = message.sender_type === 'agent';
  const isSeller = message.sender_type === 'seller';
  const isSystem = message.sender_type === 'system';
  
  // Agent name
  const agentName = 'ShadowBid';

  return (
    <motion.div
      initial={{ opacity: 0, x: isAgent ? -20 : 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.1 }}
      className={`flex ${isAgent || isSystem ? 'justify-start' : 'justify-end'}`}
    >
      <div
        className={`max-w-[80%] rounded-lg p-3 ${
          isAgent || isSystem
            ? 'bg-[var(--bg-tertiary)] border border-[var(--border)]'
            : 'bg-[var(--accent-dark)] border border-[var(--accent)]'
        }`}
      >
        <div className="flex items-center gap-2 mb-1">
          <span className="text-xs font-semibold text-[var(--fg-primary)]">
            {isAgent ? `🤖 ${agentName}` : isSeller ? `👤 ${sellerName}` : '⚙️ System'}
          </span>
          {message.offer_price && (
            <span className="text-xs font-mono font-semibold text-[var(--accent)]">
              ${message.offer_price.toFixed(2)}
            </span>
          )}
          {message.metadata?.accepted !== undefined && (
            <span
              className={`text-xs px-2 py-0.5 rounded ${
                message.metadata.accepted
                  ? 'bg-[var(--success)]/20 text-[var(--success)]'
                  : 'bg-[var(--warning)]/20 text-[var(--warning)]'
              }`}
            >
              {message.metadata.accepted ? 'Accepted' : 'Pending'}
            </span>
          )}
        </div>
        <p className="text-sm text-[var(--fg-primary)] whitespace-pre-wrap">{message.content}</p>
        {message.metadata?.reasoning && (
          <details className="mt-2">
            <summary className="text-xs text-[var(--fg-secondary)] cursor-pointer hover:text-[var(--fg-primary)]">
              View reasoning
            </summary>
            <p className="mt-1 text-xs text-[var(--fg-secondary)] font-mono bg-[var(--bg-primary)] p-2 rounded border border-[var(--border)]">
              {message.metadata.reasoning}
            </p>
          </details>
        )}
      </div>
    </motion.div>
  );
}
