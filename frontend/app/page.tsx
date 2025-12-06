'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import SearchBar from '@/components/SearchBar';
import ConversationPanel from '@/components/ConversationPanel';
import ReasoningPanel from '@/components/ReasoningPanel';
import ApprovalModal from '@/components/ApprovalModal';
import WebsiteModal from '@/components/WebsiteModal';
import Cart, { CartItem } from '@/components/Cart';
import { searchItems, startNegotiation, getNegotiation, approveDeal, streamNegotiation, Listing, Negotiation, getDashboardStats, getDashboardTimeline, getCategorySavings, getNSI, getSellerFlexibility, DashboardStats, TimelineEvent, CategorySavings, NSIData, SellerFlexibility } from '@/lib/api';
import NegotiationTimeline from '@/components/NegotiationTimeline';
import Sidebar from '@/components/Sidebar';

export default function Home() {
  const [listings, setListings] = useState<Listing[]>([]);
  const [selectedListings, setSelectedListings] = useState<Set<string>>(new Set());
  const [isSearching, setIsSearching] = useState(false);
  const [isNegotiating, setIsNegotiating] = useState(false);
  const [negotiation, setNegotiation] = useState<Negotiation | null>(null);
  const [showApprovalModal, setShowApprovalModal] = useState(false);
  const [showWebsiteModal, setShowWebsiteModal] = useState(false);
  const [cartItems, setCartItems] = useState<CartItem[]>([]);
  const [showCart, setShowCart] = useState(false);
  const [dashboardStats, setDashboardStats] = useState<DashboardStats | null>(null);
  const [timelineEvents, setTimelineEvents] = useState<TimelineEvent[]>([]);
  const [categorySavings, setCategorySavings] = useState<CategorySavings[]>([]);
  const [nsiData, setNsiData] = useState<NSIData | null>(null);
  const [sellerFlexibility, setSellerFlexibility] = useState<SellerFlexibility | null>(null);

  const handleSearch = async (query: string) => {
    setIsSearching(true);
    try {
      const results = await searchItems(query);
      const listingsArray = Array.isArray(results) ? results : (results || []);
      setListings(listingsArray);
      setSelectedListings(new Set());
      setNegotiation(null);
      setTimelineEvents([]); // Clear timeline when starting new search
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

  const handleStartNegotiation = () => {
    if (selectedListings.size === 0) return;
    setShowWebsiteModal(true);
  };

  const handleWebsiteConfirm = async (website: string) => {
    setShowWebsiteModal(false);
    if (selectedListings.size === 0) return;

    setIsNegotiating(true);
    try {
      // TODO: Pass website to backend when API supports it
      console.log('Starting negotiation on website:', website);
      const result = await startNegotiation(Array.from(selectedListings));
      
      // Open DealHub page with negotiation ID
      const dealHubUrl = `http://localhost:8000/dealhub?negotiation_id=${result.negotiation_id}`;
      window.open(dealHubUrl, '_blank');
      
      // Get initial negotiation state
      const initialNegotiation = await getNegotiation(result.negotiation_id);
      setNegotiation(initialNegotiation);
      
      // Set up real-time streaming
      const eventSource = streamNegotiation(result.negotiation_id, (update) => {
        if (update.type === 'message') {
          // Add message to timeline
          const now = new Date();
          const timeStr = now.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
          const messagePreview = update.message.content.length > 50 
            ? update.message.content.substring(0, 50) + '...' 
            : update.message.content;
          
          let eventType: 'counter' | 'response' | 'accept' | 'approval' = 'response';
          if (update.message.sender_type === 'agent') {
            if (update.message.content.toLowerCase().includes('accept') || update.message.content.toLowerCase().includes('deal')) {
              eventType = 'accept';
            } else if (update.message.offer_price) {
              eventType = 'counter';
            }
          }
          
          setTimelineEvents(prev => {
            const newEvents = [...prev, {
              id: `msg_${update.message.id}_${Date.now()}`,
              time: timeStr,
              message: `${update.message.sender_type === 'agent' ? 'Agent' : 'Seller'}: ${messagePreview}`,
              type: eventType
            }];
            // Keep only last 20 events
            return newEvents.slice(-20);
          });
          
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
          console.log('Completion event best_deal:', update.best_deal);
          setIsNegotiating(false);
          
          // Add completion event to timeline
          const now = new Date();
          const timeStr = now.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
          setTimelineEvents(prev => [...prev, {
            id: `completed_${result.negotiation_id}_${Date.now()}`,
            time: timeStr,
            message: `Negotiation completed. Best deal: $${update.best_deal?.price?.toFixed(2) || 'N/A'}`,
            type: 'accept'
          }]);
          
          // Refresh dashboard stats
          getDashboardStats().then(setDashboardStats).catch(console.error);
          
          // Refresh negotiation to get final state first
          getNegotiation(result.negotiation_id).then((negotiation) => {
            console.log('Fetched negotiation:', negotiation);
            console.log('Best deal listing ID:', negotiation.best_deal_listing_id);
            console.log('Best deal price:', negotiation.best_deal_price);
            
            if (!negotiation.best_deal_listing_id) {
              console.error('ERROR: Negotiation completed but best_deal_listing_id is missing!');
              console.error('Update best_deal:', update.best_deal);
              // Try to use the best_deal from the update event as fallback
              if (update.best_deal?.listing_id) {
                negotiation.best_deal_listing_id = update.best_deal.listing_id;
                negotiation.best_deal_price = update.best_deal.price;
                negotiation.best_deal_reasoning = update.best_deal.reasoning;
                console.log('Using best_deal from update event as fallback');
              }
            }
            
            setNegotiation(negotiation);
            // Load timeline for this specific negotiation
            getDashboardTimeline(result.negotiation_id).then(data => setTimelineEvents(data.events)).catch(console.error);
            
            // Only show modal if we have best_deal_listing_id
            if (negotiation.best_deal_listing_id) {
              console.log('Showing approval modal');
              setShowApprovalModal(true);
            } else {
              console.error('Cannot show approval modal: missing best_deal_listing_id');
            }
          }).catch((error) => {
            console.error('Error fetching negotiation:', error);
            // Try to show modal with update data as fallback
            if (update.best_deal?.listing_id) {
              console.log('Using update data as fallback for approval modal');
              setNegotiation({
                ...negotiation,
                best_deal_listing_id: update.best_deal.listing_id,
                best_deal_price: update.best_deal.price,
                best_deal_reasoning: update.best_deal.reasoning,
                status: 'completed'
              } as Negotiation);
              setShowApprovalModal(true);
            }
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
      
      // Add approval event to timeline
      const now = new Date();
      const timeStr = now.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
      setTimelineEvents(prev => [...prev, {
        id: `approval_${negotiation.id}_${Date.now()}`,
        time: timeStr,
        message: `User approved deal for $${negotiation.best_deal_price?.toFixed(2) || 'N/A'}`,
        type: 'approval'
      }]);
      
      // Refresh dashboard stats
      getDashboardStats().then(setDashboardStats).catch(console.error);
      getDashboardTimeline(negotiation?.id).then(data => setTimelineEvents(data.events)).catch(console.error);
      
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

  // Load dashboard data
  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        const [stats, categories, nsi] = await Promise.all([
          getDashboardStats(),
          getCategorySavings(),
          getNSI()
        ]);
        
        setDashboardStats(stats);
        setCategorySavings(categories.categories);
        setNsiData(nsi);
        
        // Only load timeline if there's an active negotiation
        if (negotiation?.id) {
          const timeline = await getDashboardTimeline(negotiation.id);
          setTimelineEvents(timeline.events);
        } else {
          // Clear timeline when no active negotiation
          setTimelineEvents([]);
        }
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
        // Set default values on error
        setDashboardStats({
          active_negotiations: 0,
          completed_today: 0,
          success_rate: 0,
          avg_savings: 0,
          time_saved: 0
        });
        setTimelineEvents([]);
      }
    };

    loadDashboardData();
    
    // Refresh dashboard data every 5 seconds
    const interval = setInterval(loadDashboardData, 5000);
    
    return () => clearInterval(interval);
  }, [negotiation?.id]);

  // Load seller flexibility when listings change
  useEffect(() => {
    const loadSellerFlexibility = async () => {
      if (listings.length > 0) {
        // Try to load flexibility for the first listing
        const firstListing = listings[0];
        if (firstListing && firstListing.id) {
          try {
            const flexibility = await getSellerFlexibility(firstListing.id);
            setSellerFlexibility(flexibility);
          } catch (error) {
            // Silently fail - flexibility is optional, use default based on personality
            const personality = firstListing.seller_personality || 'friendly';
            const defaultFlex = {
              'friendly': 65,
              'flexible': 75,
              'stubborn': 35
            };
            setSellerFlexibility({
              flexibility: defaultFlex[personality as keyof typeof defaultFlex] || 50,
              seller_name: firstListing.seller_name || 'Seller'
            });
          }
        }
      } else {
        setSellerFlexibility(null);
      }
    };

    loadSellerFlexibility();
  }, [listings]);

  return (
    <main className="min-h-screen relative z-10">
      {/* Top Navigation Bar */}
      <header className="border-b border-[var(--border)] bg-[var(--bg-secondary)]/90 backdrop-blur-xl sticky top-0 z-50 shadow-xl">
        <div className="w-full px-4 sm:px-6 lg:px-8 py-5">
          <div className="flex items-center justify-between">
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              className="flex items-center gap-3"
            >
              <div className="w-2.5 h-2.5 bg-[var(--accent)] rounded-full animate-pulse shadow-lg shadow-[var(--accent-glow)]"></div>
              <h1 className="text-2xl font-bold text-[var(--fg-primary)] font-mono tracking-tight">
                Shadow<span className="text-[var(--accent)]">Bid</span>
              </h1>
            </motion.div>
            
            <div className="flex items-center gap-6">
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="px-5 py-2.5 text-sm font-medium text-[var(--fg-secondary)] hover:text-[var(--fg-primary)] transition-colors font-mono"
              >
                Filters
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="px-5 py-2.5 text-sm font-medium text-[var(--fg-secondary)] hover:text-[var(--fg-primary)] transition-colors font-mono"
              >
                Saved
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="px-5 py-2.5 text-sm font-medium text-[var(--fg-secondary)] hover:text-[var(--fg-primary)] transition-colors font-mono"
              >
                Profile
              </motion.button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Layout - Split View - No Scroll */}
      <div className="w-full h-[calc(100vh-80px)] px-4 sm:px-6 lg:px-8 py-4 overflow-hidden">
        <div className="flex flex-col xl:flex-row gap-4 h-full">
          {/* Left Main Content (65%) */}
          <div className="flex-1 xl:flex-[0.65] min-w-0 flex flex-col h-full overflow-hidden">
            {/* Top Stats Row - Compact */}
            {dashboardStats && (
              <div className="mb-3 flex-shrink-0">
                <div className="grid grid-cols-4 gap-3">
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 backdrop-blur-sm shadow-lg"
                  >
                    <div className="text-[10px] text-[var(--fg-tertiary)] mb-1 font-mono uppercase tracking-wider">Active</div>
                    <div className="text-xl font-bold text-[var(--fg-primary)] font-mono">
                      {dashboardStats.active_negotiations}
                    </div>
                  </motion.div>
                  
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                    className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 backdrop-blur-sm shadow-lg"
                  >
                    <div className="text-[10px] text-[var(--fg-tertiary)] mb-1 font-mono uppercase tracking-wider">Savings</div>
                    <div className="text-xl font-bold text-[var(--accent)] font-mono">
                      ${dashboardStats.avg_savings.toFixed(2)}
                    </div>
                  </motion.div>
                  
                  {nsiData && (
                    <motion.div
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.2 }}
                      className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 backdrop-blur-sm shadow-lg"
                    >
                      <div className="text-[10px] text-[var(--fg-tertiary)] mb-1 font-mono uppercase tracking-wider">NSI</div>
                      <div className="text-xl font-bold text-[var(--fg-primary)] font-mono">
                        {nsiData.score}
                      </div>
                    </motion.div>
                  )}
                  
                  {sellerFlexibility && (
                    <motion.div
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.3 }}
                      className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 backdrop-blur-sm shadow-lg"
                    >
                      <div className="text-[10px] text-[var(--fg-tertiary)] mb-1 font-mono uppercase tracking-wider">Flexibility</div>
                      <div className="text-xl font-bold text-[var(--fg-primary)] font-mono">
                        {sellerFlexibility.flexibility}%
                      </div>
                    </motion.div>
                  )}
                </div>
              </div>
            )}

            {/* Live Negotiation Stream - Main Content Area - Scrollable */}
            <div className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 shadow-xl backdrop-blur-sm flex-1 flex flex-col min-h-0 overflow-hidden">
              <div className="flex items-center justify-between mb-2 flex-shrink-0">
                <div className="flex items-center gap-2">
                  <div className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full animate-pulse shadow-lg shadow-[var(--accent-glow)]"></div>
                  <h2 className="text-sm font-semibold text-[var(--fg-primary)] font-mono">
                    Live Negotiation Stream
                  </h2>
                </div>
                <div className="text-[9px] text-[var(--fg-tertiary)] font-mono px-1.5 py-0.5 bg-[var(--bg-tertiary)] rounded border border-[var(--border)]">
                  Real-time
                </div>
              </div>

              {/* Scrollable Content Area */}
              <div className="flex-1 overflow-y-auto space-y-2 pr-1 min-h-0">
                {/* Timeline - Compact */}
                <div className="mb-2 flex-shrink-0">
                  <NegotiationTimeline events={timelineEvents} />
                </div>

                {/* Active Negotiations / Chat View */}
                {negotiation && negotiation.conversations.length > 0 ? (
                  <div className="space-y-2">
                    {/* Reasoning Panel */}
                    {negotiation.best_deal_reasoning && (
                      <div className="mb-2">
                        <ReasoningPanel
                          reasoning={negotiation.best_deal_reasoning}
                          bestDealPrice={negotiation.best_deal_price}
                          bestDealListingId={negotiation.best_deal_listing_id}
                          listings={listings}
                          actualListings={negotiation.actual_listings || []}
                        />
                      </div>
                    )}

                    {/* Conversations */}
                    <div className="space-y-2">
                      {negotiation.conversations.map((conversation) => {
                        const listing = negotiation.actual_listings?.find((l) => l.id === conversation.listing_id) 
                          || listings.find((l) => l.id === conversation.listing_id);
                        
                        const sellerNameMap: Record<string, string> = {
                          'seller_techdeals': 'Sarah Chen',
                          'seller_bargainhunter': 'Marcus Rodriguez',
                          'seller_flexible': 'James Thompson'
                        };
                        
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
                ) : (
                  <div className="text-center py-8">
                    <div className="text-2xl mb-2 opacity-40">⚡</div>
                    <p className="text-[var(--fg-secondary)] font-mono text-[10px]">
                      No active negotiations. Start a search to begin.
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Bottom Row: Active Agent Map | Completed Negotiations | Cart - Compact */}
            <div className="grid grid-cols-3 gap-3 mt-3 flex-shrink-0">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 backdrop-blur-sm shadow-lg"
              >
                <div className="text-[10px] text-[var(--fg-tertiary)] mb-1 font-mono uppercase tracking-wider">Agent Map</div>
                <div className="text-lg font-bold text-[var(--fg-primary)] font-mono">
                  {dashboardStats?.active_negotiations || 0}
                </div>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
                className="bg-gradient-to-br from-[var(--bg-secondary)] to-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl p-3 backdrop-blur-sm shadow-lg"
              >
                <div className="text-[10px] text-[var(--fg-tertiary)] mb-1 font-mono uppercase tracking-wider">Completed</div>
                <div className="text-lg font-bold text-[var(--fg-primary)] font-mono">
                  {dashboardStats?.completed_today || 0}
                </div>
              </motion.div>

              <motion.button
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                onClick={() => setShowCart(true)}
                className="bg-gradient-to-br from-[var(--accent)] to-[var(--accent-dark)] border border-[var(--accent)] rounded-xl p-3 backdrop-blur-sm hover:shadow-[var(--shadow-glow)] transition-all text-left"
              >
                <div className="text-[10px] text-white/80 mb-1 font-mono uppercase tracking-wider">Cart</div>
                <div className="text-lg font-bold text-white font-mono">
                  {cartItems.length}
                </div>
              </motion.button>
            </div>

          </div>

          {/* Right Sidebar (35%) - Fixed Height */}
          <div className="xl:flex-[0.35] xl:flex-shrink-0 min-w-0 h-full">
            <Sidebar
              onSearch={handleSearch}
              isSearching={isSearching}
              listingsCount={listings.length}
              selectedCount={selectedListings.size}
              onStartNegotiation={handleStartNegotiation}
              isNegotiating={isNegotiating}
              listings={listings}
              selectedListings={selectedListings}
              onToggleSelection={handleToggleSelection}
            />
          </div>
        </div>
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

      {/* Website Modal */}
      <WebsiteModal
        isOpen={showWebsiteModal}
        onConfirm={handleWebsiteConfirm}
        onClose={() => setShowWebsiteModal(false)}
      />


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
