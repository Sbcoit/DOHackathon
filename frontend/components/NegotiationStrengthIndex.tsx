'use client';

import { motion } from 'framer-motion';

interface NSIProps {
  score: number;
  aggressiveness: number;
  sellerFlexibility: number;
  successLikelihood: number;
  agentConfidence: number;
}

export default function NegotiationStrengthIndex({ score, aggressiveness, sellerFlexibility, successLikelihood, agentConfidence }: NSIProps) {
  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-500';
    if (score >= 60) return 'text-yellow-500';
    return 'text-orange-500';
  };

  const getScoreLabel = (score: number) => {
    if (score >= 80) return 'Excellent';
    if (score >= 60) return 'Strong';
    if (score >= 40) return 'Moderate';
    return 'Weak';
  };

  return (
    <div className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-[var(--fg-primary)]">
          Negotiation Strength Index<sup className="text-xs">™</sup>
        </h3>
        <div className="text-right">
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ type: 'spring', stiffness: 200 }}
            className={`text-4xl font-bold ${getScoreColor(score)}`}
          >
            {score}
          </motion.div>
          <div className={`text-xs font-semibold ${getScoreColor(score)}`}>
            {getScoreLabel(score)}
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-[var(--fg-secondary)]">Aggressiveness</span>
            <span className="text-[var(--fg-primary)]">{aggressiveness}%</span>
          </div>
          <div className="w-full bg-[var(--bg-tertiary)] rounded-full h-1.5">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${aggressiveness}%` }}
              transition={{ delay: 0.2, duration: 0.5 }}
              className="h-full bg-blue-500 rounded-full"
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-[var(--fg-secondary)]">Seller Flexibility</span>
            <span className="text-[var(--fg-primary)]">{sellerFlexibility}%</span>
          </div>
          <div className="w-full bg-[var(--bg-tertiary)] rounded-full h-1.5">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${sellerFlexibility}%` }}
              transition={{ delay: 0.3, duration: 0.5 }}
              className="h-full bg-purple-500 rounded-full"
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-[var(--fg-secondary)]">Success Likelihood</span>
            <span className="text-[var(--fg-primary)]">{successLikelihood}%</span>
          </div>
          <div className="w-full bg-[var(--bg-tertiary)] rounded-full h-1.5">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${successLikelihood}%` }}
              transition={{ delay: 0.4, duration: 0.5 }}
              className="h-full bg-green-500 rounded-full"
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-[var(--fg-secondary)]">Agent Confidence</span>
            <span className="text-[var(--fg-primary)]">{agentConfidence}%</span>
          </div>
          <div className="w-full bg-[var(--bg-tertiary)] rounded-full h-1.5">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${agentConfidence}%` }}
              transition={{ delay: 0.5, duration: 0.5 }}
              className="h-full bg-[var(--accent)] rounded-full"
            />
          </div>
        </div>
      </div>
    </div>
  );
}

