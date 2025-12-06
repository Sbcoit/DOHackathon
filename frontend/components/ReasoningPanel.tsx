'use client';

import { motion } from 'framer-motion';
import { useState } from 'react';
import { Listing } from '@/lib/api';

interface ReasoningPanelProps {
  reasoning?: string;
  bestDealPrice?: number;
  bestDealListingId?: string;
  listings?: Listing[];
  actualListings?: Listing[];
}

export default function ReasoningPanel({
  reasoning,
  bestDealPrice,
  bestDealListingId,
  listings = [],
  actualListings = [],
}: ReasoningPanelProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  if (!reasoning) return null;
  
  // Replace generic seller names with actual names in the reasoning text
  const sellerNameMap: Record<string, string> = {
    'Bargain Hunter': 'Marcus Rodriguez',
    'Flexible Seller': 'James Thompson',
    'TechDeals Pro': 'Sarah Chen',
    'listing_iphone_1': 'Sarah Chen',
    'listing_iphone_2': 'Marcus Rodriguez',
    'listing_iphone_3': 'James Thompson',
    'listing_macbook_1': 'Sarah Chen',
    'listing_macbook_2': 'Marcus Rodriguez',
    'listing_airpods_1': 'Sarah Chen',
    'listing_airpods_2': 'James Thompson',
  };
  
  // Also map by seller_id patterns
  const getSellerNameFromListing = (listingId?: string) => {
    if (!listingId) return null;
    const listing = actualListings.find(l => l.id === listingId) || listings.find(l => l.id === listingId);
    if (listing?.seller_id === 'seller_techdeals') return 'Sarah Chen';
    if (listing?.seller_id === 'seller_bargainhunter') return 'Marcus Rodriguez';
    if (listing?.seller_id === 'seller_flexible') return 'James Thompson';
    return listing?.seller_name || null;
  };
  
  let processedReasoning = reasoning;
  
  // Replace generic names with actual names
  for (const [generic, actual] of Object.entries(sellerNameMap)) {
    processedReasoning = processedReasoning.replace(
      new RegExp(generic, 'gi'),
      actual
    );
  }
  
  // Replace listing IDs with seller names if we can find them
  const listingIdPattern = /listing_\w+_\d+/g;
  processedReasoning = processedReasoning.replace(listingIdPattern, (match) => {
    const sellerName = getSellerNameFromListing(match) || sellerNameMap[match] || match;
    return sellerName;
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-lg p-3 shadow-lg backdrop-blur-sm"
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full animate-pulse" />
          <h3 className="text-xs font-semibold text-[var(--fg-primary)] font-mono">Agent Reasoning</h3>
        </div>
        {(bestDealPrice || bestDealListingId) && (
          <div className="px-2 py-0.5 bg-[var(--accent)]/20 border border-[var(--accent)] rounded text-[10px]">
            <span className="font-semibold text-[var(--accent)] font-mono">
              Best Deal
            </span>
          </div>
        )}
      </div>

      {bestDealPrice && (
        <div className="mb-2 p-2 bg-[var(--accent-dark)]/30 border border-[var(--accent)] rounded-lg">
          <p className="text-[10px] text-[var(--fg-secondary)] mb-1 font-mono uppercase tracking-wider">Price</p>
          <p className="text-lg font-bold text-[var(--accent)] font-mono">
            ${bestDealPrice.toFixed(2)}
          </p>
        </div>
      )}

      <div className="space-y-1">
        <p
          className={`text-xs text-[var(--fg-primary)] leading-relaxed ${
            !isExpanded ? 'line-clamp-2' : ''
          }`}
        >
          {processedReasoning}
        </p>
        {processedReasoning.length > 150 && (
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-[10px] text-[var(--accent)] hover:text-[var(--accent-hover)] transition-colors font-mono"
          >
            {isExpanded ? 'Show less' : 'Show more'}
          </button>
        )}
      </div>
    </motion.div>
  );
}
