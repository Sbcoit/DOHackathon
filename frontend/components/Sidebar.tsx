'use client';

import { motion } from 'framer-motion';
import SearchBar from './SearchBar';
import { Listing } from '@/lib/api';

interface SidebarProps {
  onSearch: (query: string) => void;
  isSearching: boolean;
  listingsCount: number;
  selectedCount: number;
  onStartNegotiation?: () => void;
  isNegotiating?: boolean;
  listings?: Listing[];
  selectedListings?: Set<string>;
  onToggleSelection?: (listingId: string) => void;
}

export default function Sidebar({ 
  onSearch, 
  isSearching, 
  listingsCount, 
  selectedCount, 
  onStartNegotiation, 
  isNegotiating = false,
  listings = [],
  selectedListings = new Set(),
  onToggleSelection
}: SidebarProps) {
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
    <aside className="w-full xl:w-auto flex-shrink-0 h-full">
      <div className="space-y-3 h-full flex flex-col">
        {/* Search Section */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 shadow-xl backdrop-blur-sm flex-shrink-0"
        >
          <div className="flex items-center gap-2 mb-3">
            <div className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full animate-pulse shadow-lg shadow-[var(--accent-glow)]"></div>
            <h3 className="text-sm font-semibold text-[var(--fg-primary)] font-mono">
              Search
            </h3>
          </div>
          <SearchBar onSearch={onSearch} isLoading={isSearching} />
          
          {/* Items Found and Send Agents Button */}
          {listingsCount > 0 && (
            <div className="mt-3 pt-3 border-t border-[var(--border)] space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-[var(--fg-secondary)]">
                  {listingsCount} item{listingsCount !== 1 ? 's' : ''} found
                </span>
                {selectedCount > 0 && (
                  <span className="text-[var(--accent)] font-semibold font-mono">
                    {selectedCount} selected
                  </span>
                )}
              </div>
              
              {selectedCount > 0 && onStartNegotiation && (
                <motion.button
                  onClick={onStartNegotiation}
                  disabled={isNegotiating}
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="w-full px-4 py-2 bg-[var(--accent)] text-[var(--bg-primary)] font-semibold rounded-lg hover:bg-[var(--accent-hover)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-sm font-mono"
                >
                  {isNegotiating ? 'Negotiating...' : `Send Agents (${selectedCount})`}
                </motion.button>
              )}
            </div>
          )}
        </motion.div>

        {/* Found Items List */}
        {listings.length > 0 && (
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.15 }}
            className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 shadow-xl backdrop-blur-sm flex-1 flex flex-col min-h-0 overflow-hidden"
          >
            <div className="flex items-center gap-2 mb-2 flex-shrink-0">
              <div className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full"></div>
              <h3 className="text-xs font-semibold text-[var(--fg-primary)] font-mono uppercase tracking-wider">
                Found Items
              </h3>
            </div>
            <div className="flex-1 overflow-y-auto space-y-2 pr-1">
              {listings.map((listing, index) => {
                const isSelected = selectedListings.has(listing.id);
                const totalPrice = listing.initial_price + (listing.free_shipping ? 0 : listing.shipping_cost);

                return (
                  <motion.div
                    key={listing.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.05 }}
                    onClick={() => onToggleSelection?.(listing.id)}
                    className={`p-2.5 bg-[var(--bg-primary)] border rounded-lg cursor-pointer transition-all duration-200 ${
                      isSelected
                        ? 'border-[var(--accent)] ring-1 ring-[var(--accent)]/30'
                        : 'border-[var(--border)] hover:border-[var(--border-light)]'
                    }`}
                  >
                    <div className="flex items-start gap-2">
                      {isSelected && (
                        <div className="w-4 h-4 bg-[var(--accent)] rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                          <svg className="w-2.5 h-2.5 text-[var(--bg-primary)]" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                          </svg>
                        </div>
                      )}
                      <div className="flex-1 min-w-0">
                        <h4 className="text-xs font-semibold text-[var(--fg-primary)] leading-tight mb-1 line-clamp-2">
                          {listing.item_name}
                        </h4>
                        <div className="flex items-center gap-1.5 mb-1">
                          <span className="text-lg">{listing.seller_personality === 'available' ? '✅' : getPersonalityIcon(listing.seller_personality)}</span>
                          <span className="text-[10px] text-[var(--fg-secondary)]">{listing.seller_name}</span>
                        </div>
                        {listing.seller_personality !== 'available' && (
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-[var(--fg-primary)]">
                              ${listing.initial_price.toFixed(2)}
                            </span>
                            {listing.free_shipping ? (
                              <span className="text-[9px] text-[var(--success)] font-medium">FREE SHIP</span>
                            ) : (
                              <span className="text-[9px] text-[var(--fg-tertiary)]">+${listing.shipping_cost.toFixed(2)}</span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        )}

        {/* Quick Stats */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.1 }}
          className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 shadow-xl backdrop-blur-sm flex-shrink-0"
        >
          <h3 className="text-[10px] font-semibold text-[var(--fg-secondary)] uppercase tracking-wider mb-3 font-mono">
            Quick Info
          </h3>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between items-center">
              <span className="text-[var(--fg-tertiary)]">Status</span>
              <span className="text-[var(--accent)] font-mono font-semibold">Active</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-[var(--fg-tertiary)]">Agents</span>
              <span className="text-[var(--fg-primary)] font-mono font-semibold">3 Online</span>
            </div>
          </div>
        </motion.div>
      </div>
    </aside>
  );
}

