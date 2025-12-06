'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import SearchBar from '@/components/SearchBar';
import ListingsPanel from '@/components/ListingsPanel';
import ConversationPanel from '@/components/ConversationPanel';
import ReasoningPanel from '@/components/ReasoningPanel';
import ApprovalModal from '@/components/ApprovalModal';
import Cart, { CartItem } from '@/components/Cart';
import { searchItems, startNegotiation, getNegotiation, approveDeal, streamNegotiation, Listing, Negotiation } from '@/lib/api';

export default function Home() {
  const [listings, setListings] = useState<Listing[]>([]);
  const [selectedListings, setSelectedListings] = useState<Set<string>>(new Set());
  const [isSearching, setIsSearching] = useState(false);
  const [isNegotiating, setIsNegotiating] = useState(false);
  const [negotiation, setNegotiation] = useState<Negotiation | null>(null);
  const [showApprovalModal, setShowApprovalModal] = useState(false);
  const [cartItems, setCartItems] = useState<CartItem[]>([]);
  const [showCart, setShowCart] = useState(false);

  const handleSearch = async (query: string) => {
    setIsSearching(true);
    try {
      const results = await searchItems(query);
      const listingsArray = Array.isArray(results) ? results : (results || []);
      setListings(listingsArray);
      setSelectedListings(new Set());
      setNegotiation(null);
    } catch (error) {
      console.error('Search failed:', error);
      alert('Search failed. Please try again.');
      setListings([]);
    } finally {
      setIsSearching(false);
    }
  };

  const handleToggleSelection = (listingId: string) => {
    const newSelected = new Set(selectedListings);
    if (newSelected.has(listingId)) {
      newSelected.delete(listingId);
    } else {
      newSelected.add(listingId);
    }
    setSelectedListings(newSelected);
  };

  const handleStartNegotiation = async () => {
    if (selectedListings.size === 0) return;

    setIsNegotiating(true);
    try {
      const result = await startNegotiation(Array.from(selectedListings));
      
      // Get initial negotiation state
      const initialNegotiation = await getNegotiation(result.negotiation_id);
      setNegotiation(initialNegotiation);
      
      // Set up real-time streaming
      const eventSource = streamNegotiation(result.negotiation_id, (update) => {
        if (update.type === 'message') {
          // Update negotiation with new message
          setNegotiation((prev) => {
            if (!prev) return prev;
            
            const updatedConversations = prev.conversations.map((conv) => {
              if (conv.listing_id === update.message.listing_id) {
                // Check if message already exists
                const messageExists = conv.messages.some(m => m.id === update.message.id);
                if (!messageExists) {
                  return {
                    ...conv,
                    messages: [...conv.messages, update.message]
                  };
                }
              }
              return conv;
            });
            
            // If conversation doesn't exist, create it
            const conversationExists = updatedConversations.some(
              conv => conv.listing_id === update.message.listing_id
            );

            if (!conversationExists) {
              updatedConversations.push({
                id: update.message.conversation_id,
                negotiation_id: prev.id,
                listing_id: update.message.listing_id,
                messages: [update.message],
                created_at: new Date().toISOString()
              });
            }
            
            return {
              ...prev,
              conversations: updatedConversations
            };
          });
        } else if (update.type === 'completed') {
          console.log('Negotiation completed!', update);
          setIsNegotiating(false);
          
          // Refresh negotiation to get final state first
          getNegotiation(result.negotiation_id).then((negotiation) => {
            console.log('Setting negotiation and showing modal', negotiation);
            setNegotiation(negotiation);
            setShowApprovalModal(true);
          });
          
          eventSource.close();
        } else if (update.type === 'error') {
          console.error('Negotiation error:', update.message);
        }
      });

      // Also poll for completion status as a fallback (in case SSE event is missed)
      const completionPollInterval = setInterval(async () => {
        if (!isNegotiating) {
          clearInterval(completionPollInterval);
          return;
        }
        
        try {
          const currentNegotiation = await getNegotiation(result.negotiation_id);
          if (currentNegotiation.status === 'completed' && currentNegotiation.best_deal_listing_id) {
            console.log('Negotiation completed (detected via polling fallback), showing modal', currentNegotiation);
            setIsNegotiating(false);
            setNegotiation(currentNegotiation);
            setShowApprovalModal(true);
            eventSource.close();
            clearInterval(completionPollInterval);
          }
        } catch (error) {
          console.error('Error polling negotiation status:', error);
        }
      }, 2000); // Poll every 2 seconds
      
      // Cleanup on unmount or after timeout
      const timeout = setTimeout(() => {
        eventSource.close();
        if (isNegotiating) {
          setIsNegotiating(false);
        }
        clearInterval(completionPollInterval);
      }, 120000); // 2 minutes timeout

      // Store cleanup function
      return () => {
        clearTimeout(timeout);
        clearInterval(completionPollInterval);
        eventSource.close();
      };

    } catch (error) {
      console.error('Negotiation failed:', error);
      alert('Failed to start negotiation. Please try again.');
      setIsNegotiating(false);
    }
  };

  const handleApprove = async () => {
    if (!negotiation) return;

    try {
      await approveDeal(negotiation.id, true);
      
      // Add to cart
      const bestListing = listings.find((l) => l.id === negotiation.best_deal_listing_id)
        || negotiation.actual_listings?.find((l) => l.id === negotiation.best_deal_listing_id);
      
      if (bestListing && negotiation.best_deal_price) {
        const cartItem: CartItem = {
          id: `cart-${negotiation.id}-${Date.now()}`,
          item_name: bestListing.item_name,
          seller_name: bestListing.seller_name || 'Unknown',
          price: negotiation.best_deal_price,
          image_url: bestListing.image_url,
          approved_at: new Date().toISOString()
        };
        
        setCartItems((prev) => [...prev, cartItem]);
      }
      
      setShowApprovalModal(false);
      alert('Deal approved! Added to cart.');
    } catch (error) {
      console.error('Approval failed:', error);
      alert('Failed to approve deal.');
    }
  };

  const handleReject = async () => {
    if (!negotiation) return;

    try {
      await approveDeal(negotiation.id, false);
      setShowApprovalModal(false);
      alert('Deal rejected.');
    } catch (error) {
      console.error('Rejection failed:', error);
      alert('Failed to reject deal.');
    }
  };

  return (
    <main className="min-h-screen bg-[var(--bg-primary)]">
      {/* Header */}
      <header className="border-b border-[var(--border)] bg-[var(--bg-secondary)]/50 backdrop-blur-sm sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex items-center justify-between"
          >
            <div>
              <h1 className="text-3xl font-bold text-[var(--fg-primary)] mb-1">
                Shadow<span className="text-[var(--accent)]">Bid</span>
          </h1>
              <p className="text-sm text-[var(--fg-secondary)]">
                Multi-agent negotiation platform
              </p>
            </div>
          </motion.div>
        </div>
      </header>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Search Section */}
        <div className="mb-12">
          <SearchBar onSearch={handleSearch} isLoading={isSearching} />
        </div>

        {/* Listings Section */}
        {listings.length > 0 && (
          <div className="mb-12">
            <ListingsPanel
              listings={listings}
              selectedListings={selectedListings}
              onToggleSelection={handleToggleSelection}
              onStartNegotiation={handleStartNegotiation}
              isNegotiating={isNegotiating}
            />
          </div>
        )}

        {/* Negotiation Section */}
        {negotiation && negotiation.conversations.length > 0 && (
          <div className="mb-12 space-y-6">
            <h2 className="text-2xl font-semibold text-[var(--fg-primary)] mb-4">
              Negotiation Progress
            </h2>

            {/* Reasoning Panel */}
            {negotiation.best_deal_reasoning && (
              <ReasoningPanel
                reasoning={negotiation.best_deal_reasoning}
                bestDealPrice={negotiation.best_deal_price}
                bestDealListingId={negotiation.best_deal_listing_id}
                listings={listings}
                actualListings={negotiation.actual_listings || []}
            />
            )}

            {/* Conversations */}
            <div className="space-y-4">
              {negotiation.conversations.map((conversation) => {
                // Try to find listing in actual_listings first (from negotiation), then in aggregated listings
                const listing = negotiation.actual_listings?.find((l) => l.id === conversation.listing_id) 
                  || listings.find((l) => l.id === conversation.listing_id);
                
                // Hardcoded seller name mapping as fallback
                const sellerNameMap: Record<string, string> = {
                  'seller_techdeals': 'Sarah Chen',
                  'seller_bargainhunter': 'Marcus Rodriguez',
                  'seller_flexible': 'James Thompson'
                };
                
                // Get seller name with fallback to mapping
                let sellerName = listing?.seller_name || 'Unknown';
                if (listing?.seller_id && sellerNameMap[listing.seller_id]) {
                  sellerName = sellerNameMap[listing.seller_id];
                }
                
                return (
                  <ConversationPanel
                    key={conversation.id}
                    conversation={conversation}
                    listingName={listing?.item_name || 'Unknown'}
                    sellerName={sellerName}
                  />
                );
              })}
            </div>
          </div>
        )}

        {/* Empty State */}
        {listings.length === 0 && !isSearching && (
          <div className="text-center py-20">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="max-w-md mx-auto"
            >
              <div className="text-6xl mb-4">🔍</div>
              <h2 className="text-2xl font-semibold text-[var(--fg-primary)] mb-2">
                Start Your Search
              </h2>
              <p className="text-[var(--fg-secondary)]">
                Search for items to begin negotiating with AI agents
              </p>
            </motion.div>
          </div>
        )}
        </div>

      {/* Approval Modal */}
      <ApprovalModal
        negotiation={negotiation}
        listings={listings}
        isOpen={showApprovalModal}
        onApprove={handleApprove}
        onReject={handleReject}
        onClose={() => setShowApprovalModal(false)}
      />

      {/* Cart Icon Button */}
      <motion.button
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.9 }}
        onClick={() => setShowCart(true)}
        className="fixed bottom-8 right-8 w-16 h-16 bg-[var(--accent)] text-white rounded-full shadow-lg flex items-center justify-center z-40 hover:bg-[var(--accent-dark)] transition-colors"
      >
        <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
        </svg>
        {cartItems.length > 0 && (
          <motion.span
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="absolute -top-2 -right-2 bg-red-500 text-white text-xs font-bold rounded-full w-6 h-6 flex items-center justify-center"
          >
            {cartItems.length}
          </motion.span>
        )}
      </motion.button>

      {/* Cart Modal */}
      {showCart && (
        <Cart
          items={cartItems}
          onClose={() => setShowCart(false)}
        />
      )}
      </main>
  );
}
