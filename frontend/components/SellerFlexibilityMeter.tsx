'use client';

import { motion } from 'framer-motion';

interface SellerFlexibilityMeterProps {
  flexibility: number;
  sellerName?: string;
}

export default function SellerFlexibilityMeter({ flexibility, sellerName }: SellerFlexibilityMeterProps) {
  const getFlexibilityLabel = (flex: number) => {
    if (flex >= 80) return 'Very Flexible';
    if (flex >= 60) return 'Flexible';
    if (flex >= 40) return 'Moderate';
    if (flex >= 20) return 'Stubborn';
    return 'Very Stubborn';
  };

  const getFlexibilityColor = (flex: number) => {
    if (flex >= 60) return 'from-green-500 to-emerald-500';
    if (flex >= 40) return 'from-yellow-500 to-orange-500';
    return 'from-orange-500 to-red-500';
  };

  return (
    <div className="bg-[var(--bg-secondary)] border border-[var(--border)] rounded-xl p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-[var(--fg-primary)]">
          Seller Flexibility Meter
        </h3>
        {sellerName && (
          <span className="text-xs text-[var(--fg-secondary)]">{sellerName}</span>
        )}
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-[var(--fg-secondary)]">Flexibility</span>
          <span className="text-lg font-bold text-[var(--fg-primary)]">{flexibility}%</span>
        </div>

        <div className="w-full bg-[var(--bg-tertiary)] rounded-full h-4 overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${flexibility}%` }}
            transition={{ delay: 0.2, duration: 0.8, ease: 'easeOut' }}
            className={`h-full bg-gradient-to-r ${getFlexibilityColor(flexibility)} rounded-full`}
          />
        </div>

        <div className="text-center">
          <span className="text-xs text-[var(--fg-secondary)]">
            {getFlexibilityLabel(flexibility)}
          </span>
        </div>

        <div className="mt-4 pt-4 border-t border-[var(--border)]">
          <p className="text-xs text-[var(--fg-tertiary)] text-center">
            AI-estimated price movement openness
          </p>
        </div>
      </div>
    </div>
  );
}

