'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { useEffect, useState } from 'react';

interface TimelineEvent {
  id: string;
  time: string;
  message: string;
  type: 'counter' | 'response' | 'accept' | 'approval';
}

interface NegotiationTimelineProps {
  events: TimelineEvent[];
}

export default function NegotiationTimeline({ events: initialEvents }: NegotiationTimelineProps) {
  const [events, setEvents] = useState<TimelineEvent[]>(initialEvents);

  useEffect(() => {
    setEvents(initialEvents);
  }, [initialEvents]);

  const getEventIcon = (type: string) => {
    switch (type) {
      case 'counter':
        return '💬';
      case 'response':
        return '📨';
      case 'accept':
        return '✅';
      case 'approval':
        return '🎯';
      default:
        return '•';
    }
  };

  // Auto-scroll to bottom when new events arrive
  useEffect(() => {
    const timelineContainer = document.getElementById('timeline-container');
    if (timelineContainer) {
      timelineContainer.scrollTop = timelineContainer.scrollHeight;
    }
  }, [events]);

  const getEventColor = (type: string) => {
    switch (type) {
      case 'counter':
        return 'text-blue-500';
      case 'response':
        return 'text-purple-500';
      case 'accept':
        return 'text-green-500';
      case 'approval':
        return 'text-[var(--accent)]';
      default:
        return 'text-[var(--fg-secondary)]';
    }
  };

  return (
    <div className="bg-gradient-to-br from-[var(--bg-secondary)]/60 to-[var(--bg-tertiary)]/60 border border-[var(--border)] rounded-lg p-3 backdrop-blur-sm shadow-lg">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className="w-1.5 h-1.5 bg-[var(--accent)] rounded-full animate-pulse shadow-lg shadow-[var(--accent-glow)]"></div>
          <h3 className="text-xs font-semibold text-[var(--fg-primary)] font-mono uppercase tracking-wider">Timeline</h3>
        </div>
        <span className="text-[10px] text-[var(--fg-tertiary)] font-mono px-1.5 py-0.5 bg-[var(--bg-tertiary)] rounded border border-[var(--border)]">Live</span>
      </div>
      
      <div id="timeline-container" className="space-y-1.5 max-h-28 overflow-y-auto pr-1">
        <AnimatePresence>
          {events.map((event, index) => (
            <motion.div
              key={`${event.id}_${index}_${event.time}`}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ delay: index * 0.05 }}
              className="flex items-start gap-2"
            >
              <div className="flex flex-col items-center pt-0.5">
                <div className={`text-sm ${getEventColor(event.type)}`}>
                  {getEventIcon(event.type)}
                </div>
                {index < events.length - 1 && (
                  <div className="w-0.5 h-6 bg-[var(--border)] mt-1"></div>
                )}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5 mb-0.5">
                  <span className="text-[10px] font-mono text-[var(--fg-tertiary)]">{event.time}</span>
                  <span className={`text-[9px] font-semibold ${getEventColor(event.type)} uppercase tracking-wider`}>
                    {event.type}
                  </span>
                </div>
                <p className="text-[11px] text-[var(--fg-primary)] leading-tight line-clamp-2">{event.message}</p>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
        
        {events.length === 0 && (
          <div className="text-center py-8 text-[var(--fg-secondary)]">
            <p className="text-sm">No activity yet. Start a negotiation to see the timeline.</p>
          </div>
        )}
      </div>
    </div>
  );
}

