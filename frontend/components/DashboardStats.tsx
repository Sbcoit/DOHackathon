'use client';

import { motion } from 'framer-motion';
import { useEffect, useState } from 'react';

interface DashboardStatsProps {
  stats: {
    activeNegotiations: number;
    completedToday: number;
    successRate: number;
    avgSavings: number;
    timeSaved: number;
  };
}

export default function DashboardStats({ stats }: DashboardStatsProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6"
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-[var(--fg-secondary)]">Active Negotiations</span>
          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
        </div>
        <div className="text-3xl font-bold text-[var(--fg-primary)]">{stats.activeNegotiations}</div>
        <div className="text-xs text-[var(--fg-tertiary)] mt-1">running</div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6"
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-[var(--fg-secondary)]">Completed Today</span>
          <span className="text-xs text-[var(--fg-tertiary)]">24h</span>
        </div>
        <div className="text-3xl font-bold text-[var(--fg-primary)]">{stats.completedToday}</div>
        <div className="text-xs text-[var(--fg-tertiary)] mt-1">negotiations</div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6"
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-[var(--fg-secondary)]">Success Rate</span>
          <span className="text-xs text-green-500">✓</span>
        </div>
        <div className="text-3xl font-bold text-[var(--fg-primary)]">{stats.successRate}%</div>
        <div className="text-xs text-[var(--fg-tertiary)] mt-1">acceptance</div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6"
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-[var(--fg-secondary)]">Avg. Savings</span>
          <span className="text-xs text-[var(--accent)]">💰</span>
        </div>
        <div className="text-3xl font-bold text-[var(--fg-primary)]">${stats.avgSavings.toFixed(2)}</div>
        <div className="text-xs text-[var(--fg-tertiary)] mt-1">per item</div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6"
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-[var(--fg-secondary)]">Time Saved</span>
          <span className="text-xs text-[var(--fg-tertiary)]">⏱️</span>
        </div>
        <div className="text-3xl font-bold text-[var(--fg-primary)]">~{stats.timeSaved.toFixed(1)}h</div>
        <div className="text-xs text-[var(--fg-tertiary)] mt-1">human time</div>
      </motion.div>
    </div>
  );
}

