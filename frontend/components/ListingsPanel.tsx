'use client';

import { Listing } from '@/lib/api';
import { motion } from 'framer-motion';

interface ListingsPanelProps {
  listings: Listing[];
  selectedListings: Set<string>;
  onToggleSelection: (listingId: string) => void;
  onStartNegotiation: () => void;
  isNegotiating?: boolean;
}

export default function ListingsPanel({
  listings,
  selectedListings,
  onToggleSelection,
  onStartNegotiation,
  isNegotiating = false,
}: ListingsPanelProps) {
  const getPersonalityColor = (personality: string) => {
    switch (personality.toLowerCase()) {
      case 'friendly':
        return 'text-[var(--success)]';
      case 'flexible':
        return 'text-[var(--accent)]';
      case 'stubborn':
        return 'text-[var(--warning)]';
      default:
        return 'text-[var(--fg-secondary)]';
    }
  };

  const getPersonalityIcon = (personality: string) => {
    switch (personality.toLowerCase()) {
      case 'friendly':
        return '😊';
      case 'flexible':
        return '🤝';
      case 'stubborn':
        return '💪';
      default:
        return '👤';
    }
  };

  return (
    <div className="space-y-4">
      {listings.length > 0 && (
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-semibold text-[var(--fg-primary)]">
            {listings.length} item{listings.length !== 1 ? 's' : ''} available
          </h2>
          {selectedListings.size > 0 && (
            <motion.button
              onClick={onStartNegotiation}
              disabled={isNegotiating}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="px-6 py-2.5 bg-[var(--accent)] text-[var(--bg-primary)] font-semibold rounded-lg hover:bg-[var(--accent-hover)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {isNegotiating ? 'Negotiating...' : `Send Agents to Negotiate (${selectedListings.size})`}
            </motion.button>
          )}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {listings.map((listing, index) => {
          const isSelected = selectedListings.has(listing.id);
          const totalPrice = listing.initial_price + (listing.free_shipping ? 0 : listing.shipping_cost);

          return (
            <motion.div
              key={listing.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              onClick={() => onToggleSelection(listing.id)}
              className={`p-5 bg-[var(--bg-secondary)] border rounded-xl cursor-pointer transition-all duration-200 ${
                isSelected
                  ? 'border-[var(--accent)] ring-2 ring-[var(--accent)]/20'
                  : 'border-[var(--border)] hover:border-[var(--border-light)]'
              }`}
            >
              {/* Image - Show for all listings, including aggregated ones */}
              {listing.image_url ? (
                <div className="mb-4 rounded-lg overflow-hidden bg-[var(--bg-tertiary)] aspect-video">
                  <img 
                    src={listing.image_url} 
                    alt={listing.item_name}
                    className="w-full h-full object-cover"
                    onError={(e) => {
                      // Hide image container if image fails to load
                      e.currentTarget.parentElement!.style.display = 'none';
                    }}
                  />
                </div>
              ) : (
                // Placeholder for listings without images
                <div className="mb-4 rounded-lg overflow-hidden bg-[var(--bg-tertiary)] aspect-video flex items-center justify-center">
                  <div className="text-[var(--fg-tertiary)] text-sm">No image available</div>
                </div>
              )}
              
              <div className="flex items-start justify-between mb-3">
                <h3 className="font-semibold text-[var(--fg-primary)] text-lg leading-tight">
                  {listing.item_name}
                </h3>
                {isSelected && (
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    className="w-6 h-6 bg-[var(--accent)] rounded-full flex items-center justify-center"
                  >
                    <svg className="w-4 h-4 text-[var(--bg-primary)]" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  </motion.div>
                )}
              </div>

              <div className="space-y-2 mb-4">
                <div className="flex items-center gap-2">
                  <span className="text-2xl">{listing.seller_personality === 'available' ? '✅' : getPersonalityIcon(listing.seller_personality)}</span>
                  <div>
                    <p className="text-sm text-[var(--fg-secondary)]">{listing.seller_name}</p>
                    <p className={`text-xs font-medium ${listing.seller_personality === 'available' ? 'text-[var(--success)]' : getPersonalityColor(listing.seller_personality)}`}>
                      {listing.seller_personality === 'available' ? 'Available' : listing.seller_personality.charAt(0).toUpperCase() + listing.seller_personality.slice(1)}
                    </p>
                  </div>
                </div>

                {listing.seller_personality !== 'available' && (
                <div className="pt-2 border-t border-[var(--border)]">
                  <p className="text-2xl font-bold text-[var(--fg-primary)] mb-1">
                    ${listing.initial_price.toFixed(2)}
                  </p>
                  <div className="flex items-center gap-2 text-sm text-[var(--fg-secondary)]">
                    <span>Shipping: {listing.free_shipping ? (
                      <span className="text-[var(--success)] font-medium">FREE</span>
                    ) : (
                      `$${listing.shipping_cost.toFixed(2)}`
                    )}</span>
                  </div>
                  <p className="text-xs text-[var(--fg-tertiary)] mt-1">
                    Total: <span className="font-semibold text-[var(--fg-primary)]">${totalPrice.toFixed(2)}</span>
                  </p>
                </div>
                )}

                {listing.seller_personality !== 'available' && (
                <div className="pt-2">
                  <span className="inline-block px-2 py-1 text-xs font-medium bg-[var(--bg-tertiary)] text-[var(--fg-secondary)] rounded">
                    {listing.condition}
                  </span>
                </div>
                )}
              </div>

              {listing.description && (
                <p className="text-xs text-[var(--fg-tertiary)] line-clamp-2 mt-3">
                  {listing.description}
                </p>
              )}
            </motion.div>
          );
        })}
      </div>

      {listings.length === 0 && (
        <div className="text-center py-12">
          <p className="text-[var(--fg-secondary)]">No listings found. Try a different search.</p>
        </div>
      )}
    </div>
  );
}
