import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface Listing {
  id: string;
  item_name: string;
  seller_id: string;
  seller_name: string;
  seller_personality: string;
  initial_price: number;
  condition: string;
  shipping_cost: number;
  free_shipping: boolean;
  description?: string;
  image_url?: string;
  created_at: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  sender_type: string;
  content: string;
  offer_price?: number;
  metadata?: {
    reasoning?: string;
    action?: string;
    accepted?: boolean;
    concessions?: Record<string, any>;
  };
  created_at: string;
}

export interface Conversation {
  id: number;
  negotiation_id: number;
  listing_id: string;
  messages: Message[];
  created_at: string;
}

export interface Negotiation {
  id: number;
  search_query: string;
  status: 'pending' | 'negotiating' | 'completed' | 'approved' | 'rejected';
  best_deal_listing_id?: string;
  best_deal_price?: number;
  best_deal_reasoning?: string;
  created_at: string;
  completed_at?: string;
  conversations: Conversation[];
  actual_listings?: Listing[];  // Actual listings for conversation matching
}

export const searchItems = async (query: string): Promise<Listing[]> => {
  try {
  const response = await api.post('/api/search', { query });
    console.log('API response:', response);
    console.log('API response.data:', response.data);
    console.log('API response.data.listings:', response.data.listings);
    
    // Handle both direct listings array and wrapped response
    let listings: Listing[] = [];
    if (Array.isArray(response.data)) {
      listings = response.data;
    } else if (response.data.listings) {
      listings = response.data.listings;
    } else if (response.data.data && response.data.data.listings) {
      listings = response.data.data.listings;
    }
    
    return listings;
  } catch (error: any) {
    console.error('Search API error:', error);
    console.error('Error response:', error.response?.data);
    throw error;
  }
};

export const startNegotiation = async (listingIds: string[]): Promise<{ negotiation_id: number; status: string }> => {
  const response = await api.post('/api/negotiate/start', { listing_ids: listingIds });
  return response.data;
};

export const getNegotiation = async (negotiationId: number): Promise<Negotiation> => {
  const response = await api.get(`/api/negotiations/${negotiationId}`);
  return response.data;
};

export const approveDeal = async (negotiationId: number, approved: boolean): Promise<void> => {
  await api.post(`/api/negotiations/${negotiationId}/approve`, { approved });
};

export type StreamUpdate = 
  | { type: 'connected'; negotiation_id: number }
  | { type: 'message'; message: Message & { listing_id: string } }
  | { type: 'completed'; negotiation_id: number; best_deal: { listing_id?: string; price?: number; reasoning?: string } }
  | { type: 'error'; message: string };

export const streamNegotiation = (
  negotiationId: number,
  onUpdate: (update: StreamUpdate) => void
): EventSource => {
  const eventSource = new EventSource(`${API_BASE_URL}/api/negotiations/${negotiationId}/stream`);
  
  eventSource.onmessage = (event) => {
    try {
      const update = JSON.parse(event.data) as StreamUpdate;
      onUpdate(update);
    } catch (error) {
      console.error('Failed to parse SSE message:', error);
    }
  };
  
  eventSource.onerror = (error) => {
    console.error('SSE error:', error);
    eventSource.close();
  };
  
  return eventSource;
};
