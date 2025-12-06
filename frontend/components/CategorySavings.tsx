'use client';

import { motion } from 'framer-motion';

interface CategorySavings {
  category: string;
  savings: number;
}

interface CategorySavingsProps {
  categories: CategorySavings[];
}

export default function CategorySavings({ categories }: CategorySavingsProps) {
  const maxSavings = Math.max(...categories.map(c => c.savings), 1);

  return (
    <div className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6">
      <h3 className="text-lg font-semibold text-[var(--fg-primary)] mb-6">
        Average Savings Per Category
      </h3>
      
      <div className="space-y-4">
        {categories.map((category, index) => (
          <motion.div
            key={category.category}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.1 }}
            className="space-y-2"
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-[var(--fg-primary)]">
                {category.category}
              </span>
              <span className="text-sm font-bold text-[var(--accent)]">
                ${category.savings.toFixed(2)} saved
              </span>
            </div>
            <div className="w-full bg-[var(--bg-tertiary)] rounded-full h-2 overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${(category.savings / maxSavings) * 100}%` }}
                transition={{ delay: index * 0.1 + 0.3, duration: 0.5 }}
                className="h-full bg-gradient-to-r from-[var(--accent)] to-[var(--accent-hover)] rounded-full"
              />
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

