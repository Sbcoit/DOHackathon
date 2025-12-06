'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface WebsiteModalProps {
  isOpen: boolean;
  onConfirm: (website: string) => void;
  onClose: () => void;
}

export default function WebsiteModal({
  isOpen,
  onConfirm,
  onClose,
}: WebsiteModalProps) {
  const [website, setWebsite] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (website.trim()) {
      onConfirm(website);
      setWebsite('');
    }
  };

  const handleClose = () => {
    setWebsite('');
    onClose();
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={handleClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
          >
            <div className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-2xl shadow-xl max-w-lg w-full">
              <div className="p-6 border-b border-[var(--border)]">
                <div className="flex items-center justify-between">
                  <h2 className="text-2xl font-bold text-[var(--fg-primary)]">
                    Select Website
                  </h2>
                  <button
                    onClick={handleClose}
                    className="text-[var(--fg-secondary)] hover:text-[var(--fg-primary)] transition-colors"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
                <p className="text-sm text-[var(--fg-secondary)] mt-2">
                  Choose where to send the agents for negotiation
                </p>
              </div>

              <form onSubmit={handleSubmit} className="p-6 space-y-6">
                {/* URL Input */}
                <div>
                  <label className="block text-sm font-semibold text-[var(--fg-primary)] mb-2">
                    Enter website URL
                  </label>
                  <input
                    type="url"
                    value={website}
                    onChange={(e) => {
                      setWebsite(e.target.value);
                    }}
                    placeholder="https://example.com"
                    className="w-full px-4 py-3 bg-[var(--bg-tertiary)] border border-[var(--border)] rounded-lg text-[var(--fg-primary)] placeholder-[var(--fg-tertiary)] focus:outline-none focus:ring-2 focus:ring-[var(--accent)] focus:border-transparent transition-all"
                  />
                </div>

                {/* Action Buttons */}
                <div className="flex gap-3 pt-4 border-t border-[var(--border)]">
                  <motion.button
                    type="button"
                    onClick={handleClose}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className="flex-1 px-6 py-3 bg-[var(--bg-tertiary)] border border-[var(--border)] text-[var(--fg-primary)] font-semibold rounded-lg hover:bg-[var(--bg-primary)] transition-colors"
                  >
                    Cancel
                  </motion.button>
                  <motion.button
                    type="submit"
                    disabled={!website.trim()}
                    whileHover={{ scale: website.trim() ? 1.02 : 1 }}
                    whileTap={{ scale: website.trim() ? 0.98 : 1 }}
                    className="flex-1 px-6 py-3 bg-[var(--accent)] text-[var(--bg-primary)] font-semibold rounded-lg hover:bg-[var(--accent-hover)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    Send Agents
                  </motion.button>
                </div>
              </form>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

