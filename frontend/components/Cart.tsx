'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { useState } from 'react';

export interface CartItem {
  id: string;
  item_name: string;
  seller_name: string;
  price: number;
  image_url?: string;
  approved_at: string;
}

interface CartProps {
  items: CartItem[];
  onClose: () => void;
}

export default function Cart({ items, onClose }: CartProps) {
  const total = items.reduce((sum, item) => sum + item.price, 0);

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
        className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.9, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.9, y: 20 }}
          onClick={(e) => e.stopPropagation()}
          className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-2xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto"
        >
          <div className="p-6 border-b border-[var(--border)] sticky top-0 bg-[var(--bg-secondary)] z-10">
            <div className="flex items-center justify-between">
              <h2 className="text-2xl font-bold text-[var(--fg-primary)]">
                Shopping Cart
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

          <div className="p-6">
            {items.length === 0 ? (
              <div className="text-center py-12">
                <div className="text-6xl mb-4">🛒</div>
                <p className="text-[var(--fg-secondary)] text-lg">
                  Your cart is empty
                </p>
                <p className="text-[var(--fg-tertiary)] text-sm mt-2">
                  Approved deals will appear here
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {items.map((item) => (
                  <motion.div
                    key={item.id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    className="flex items-center gap-4 p-4 bg-[var(--bg-tertiary)] border border-[var(--border)] rounded-xl"
                  >
                    {item.image_url && (
                      <img
                        src={item.image_url}
                        alt={item.item_name}
                        className="w-20 h-20 object-cover rounded-lg"
                        onError={(e) => {
                          (e.target as HTMLImageElement).style.display = 'none';
                        }}
                      />
                    )}
                    <div className="flex-1">
                      <h3 className="font-semibold text-[var(--fg-primary)] mb-1">
                        {item.item_name}
                      </h3>
                      <p className="text-sm text-[var(--fg-secondary)]">
                        Seller: {item.seller_name}
                      </p>
                      <p className="text-xs text-[var(--fg-tertiary)] mt-1">
                        Approved on {new Date(item.approved_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xl font-bold text-[var(--accent)]">
                        ${item.price.toFixed(2)}
                      </p>
                    </div>
                  </motion.div>
                ))}
                
                <div className="mt-6 pt-6 border-t border-[var(--border)]">
                  <div className="flex items-center justify-between">
                    <span className="text-lg font-semibold text-[var(--fg-primary)]">
                      Total:
                    </span>
                    <span className="text-2xl font-bold text-[var(--accent)]">
                      ${total.toFixed(2)}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

