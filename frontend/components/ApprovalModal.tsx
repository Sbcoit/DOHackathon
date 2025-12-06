'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { Negotiation, Listing } from '@/lib/api';

interface ApprovalModalProps {
  negotiation: Negotiation | null;
  listings: Listing[];
  isOpen: boolean;
  onApprove: () => void;
  onReject: () => void;
  onClose: () => void;
}

export default function ApprovalModal({
  negotiation,
  listings,
  isOpen,
  onApprove,
  onReject,
  onClose,
}: ApprovalModalProps) {
  // Don't render if not open or no negotiation data
  if (!isOpen || !negotiation) return null;
  
  // If no best deal yet, show loading state
  if (!negotiation.best_deal_listing_id) {
    return (
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center"
            onClick={onClose}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="bg-white rounded-lg p-6 max-w-md w-full mx-4"
              onClick={(e) => e.stopPropagation()}
            >
              <p>Loading deal details...</p>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    );
  }

  const bestListing = listings.find((l) => l.id === negotiation.best_deal_listing_id);
  
  // Hardcoded seller name mapping as fallback
  const sellerNameMap: Record<string, string> = {
    'seller_techdeals': 'Sarah Chen',
    'seller_bargainhunter': 'Marcus Rodriguez',
    'seller_flexible': 'James Thompson'
  };
  
  // Get correct seller name with fallback to mapping
  const getSellerName = (listing: Listing | undefined) => {
    if (!listing) return 'Unknown Seller';
    if (listing.seller_id && sellerNameMap[listing.seller_id]) {
      return sellerNameMap[listing.seller_id];
    }
    return listing.seller_name || 'Unknown Seller';
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
          >
            <div className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-2xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
              <div className="p-6 border-b border-[var(--border)]">
                <div className="flex items-center justify-between">
                  <h2 className="text-2xl font-bold text-[var(--fg-primary)]">
                    Deal Approval
                  </h2>
                  <button
                    onClick={onClose}
                    className="text-[var(--fg-secondary)] hover:text-[var(--fg-primary)] transition-colors"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
              </div>

              <div className="p-6 space-y-6">
                {bestListing && (
                  <div className="bg-[var(--bg-tertiary)] border border-[var(--accent)] rounded-xl p-5">
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <h3 className="text-xl font-semibold text-[var(--fg-primary)] mb-2">
                          {bestListing.item_name}
                        </h3>
                        <p className="text-sm text-[var(--fg-secondary)]">
                          Seller: {getSellerName(bestListing)}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-3xl font-bold text-[var(--accent)] mb-1">
                          ${negotiation.best_deal_price?.toFixed(2) || bestListing.initial_price.toFixed(2)}
                        </p>
                        <p className="text-xs text-[var(--fg-tertiary)]">
                          {bestListing.free_shipping ? 'Free shipping' : `+$${bestListing.shipping_cost.toFixed(2)} shipping`}
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {negotiation.best_deal_reasoning && (
                  <div>
                    <h4 className="text-sm font-semibold text-[var(--fg-primary)] mb-2">
                      Agent Reasoning
                    </h4>
                    <p className="text-sm text-[var(--fg-secondary)] bg-[var(--bg-tertiary)] p-4 rounded-lg border border-[var(--border)]">
                      {(() => {
                        // Replace generic seller names with actual names
                        const sellerNameMap: Record<string, string> = {
                          'Bargain Hunter': 'Marcus Rodriguez',
                          'Flexible Seller': 'James Thompson',
                          'TechDeals Pro': 'Sarah Chen',
                          'Listing 1': 'Sarah Chen',
                          'Listing 2': 'Marcus Rodriguez',
                          'Listing 3': 'James Thompson',
                          'listing_iphone_1': 'Sarah Chen',
                          'listing_iphone_2': 'Marcus Rodriguez',
                          'listing_iphone_3': 'James Thompson',
                          'listing_macbook_1': 'Sarah Chen',
                          'listing_macbook_2': 'Marcus Rodriguez',
                          'listing_airpods_1': 'Sarah Chen',
                          'listing_airpods_2': 'James Thompson',
                        };
                        
                        let processedReasoning = negotiation.best_deal_reasoning;
                        for (const [generic, actual] of Object.entries(sellerNameMap)) {
                          processedReasoning = processedReasoning.replace(
                            new RegExp(generic.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi'),
                            actual
                          );
                        }
                        return processedReasoning;
                      })()}
                    </p>
                  </div>
                )}

                <div className="pt-4 border-t border-[var(--border)]">
                  <h4 className="text-sm font-semibold text-[var(--fg-primary)] mb-3">
                    Conversation History
                  </h4>
                  <div className="space-y-3 max-h-64 overflow-y-auto">
                    {(() => {
                      const bestDealConversation = negotiation.conversations.find(
                        (c) => c.listing_id === negotiation.best_deal_listing_id
                      );
                      
                      // Find the actual listing for this conversation to get the correct seller name
                      const conversationListing = negotiation.actual_listings?.find(
                        (l) => l.id === negotiation.best_deal_listing_id
                      ) || bestListing;
                      
                      return bestDealConversation?.messages.map((msg) => {
                        const sellerName = msg.sender_type === 'seller' 
                          ? getSellerName(conversationListing)
                          : 'ShadowBid';
                        
                        return (
                          <div
                            key={msg.id}
                            className={`text-xs p-2 rounded ${
                              msg.sender_type === 'agent'
                                ? 'bg-[var(--bg-tertiary)]'
                                : 'bg-[var(--accent-dark)]/30'
                            }`}
                          >
                            <span className="font-semibold">
                              {msg.sender_type === 'agent' ? '🤖 ShadowBid' : `👤 ${sellerName}`}:
                            </span>{' '}
                            {msg.content}
                            {msg.offer_price && (
                              <span className="ml-2 font-mono text-[var(--accent)]">
                                (${msg.offer_price.toFixed(2)})
                              </span>
                            )}
                          </div>
                        );
                      });
                    })()}
                  </div>
                </div>
              </div>

              <div className="p-6 border-t border-[var(--border)] flex gap-3">
                <motion.button
                  onClick={onReject}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="flex-1 px-6 py-3 bg-[var(--bg-tertiary)] border border-[var(--border)] text-[var(--fg-primary)] font-semibold rounded-lg hover:bg-[var(--bg-primary)] transition-colors"
                >
                  Reject
                </motion.button>
                <motion.button
                  onClick={onApprove}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="flex-1 px-6 py-3 bg-[var(--success)] text-white font-semibold rounded-lg hover:bg-[var(--success)]/90 transition-colors"
                >
                  Approve Deal
                </motion.button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
