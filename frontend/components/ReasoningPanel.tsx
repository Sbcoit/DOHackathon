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
      className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-5"
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="w-2 h-2 bg-[var(--accent)] rounded-full animate-pulse" />
          <h3 className="font-semibold text-[var(--fg-primary)]">Agent Reasoning</h3>
        </div>
        {(bestDealPrice || bestDealListingId) && (
          <div className="px-3 py-1 bg-[var(--accent)]/20 border border-[var(--accent)] rounded-lg">
            <span className="text-sm font-semibold text-[var(--accent)]">
              Best Deal Selected
            </span>
          </div>
        )}
      </div>

      {bestDealPrice && (
        <div className="mb-4 p-3 bg-[var(--accent-dark)]/30 border border-[var(--accent)] rounded-lg">
          <p className="text-xs text-[var(--fg-secondary)] mb-1">Selected Price</p>
          <p className="text-2xl font-bold text-[var(--accent)]">
            ${bestDealPrice.toFixed(2)}
          </p>
        </div>
      )}

      <div className="space-y-2">
        <p
          className={`text-sm text-[var(--fg-primary)] ${
            !isExpanded ? 'line-clamp-3' : ''
          }`}
        >
          {processedReasoning}
        </p>
        {processedReasoning.length > 150 && (
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-xs text-[var(--accent)] hover:text-[var(--accent-hover)] transition-colors"
          >
            {isExpanded ? 'Show less' : 'Show more'}
          </button>
        )}
      </div>
    </motion.div>
  );
}
