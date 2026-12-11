import React, { useEffect, useState, useRef } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { notificationsAPI } from '../services/api';

export default function NotificationBell() {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [retryAction, setRetryAction] = useState(null);
  const panelRef = useRef(null);
  const navigate = useNavigate();

  const fetchNotifications = async (showLoading = false) => {
    if (showLoading) setLoading(true);
    setError(null);
    setRetryAction(null);
    try {
      const { data } = await notificationsAPI.list({ limit: 15 });
      setItems(data.notifications || []);
      setUnread(data.unread_count || 0);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to load notifications. Please try again.');
      setRetryAction(() => () => fetchNotifications(true));
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  useEffect(() => {
    fetchNotifications(true);
    const timer = setInterval(() => fetchNotifications(), 30000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const handleOutside = (e) => {
      if (panelRef.current && !panelRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  const handleMarkRead = async (notif) => {
    try {
      if (!notif.is_read) {
        await notificationsAPI.markRead(notif.id);
        setUnread((u) => Math.max(0, u - 1));
        setItems((prev) => prev.map((x) => (x.id === notif.id ? { ...x, is_read: true } : x)));
      }
      setError(null);
      setRetryAction(null);
      setOpen(false);
      if (notif.link) navigate(notif.link);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to update this notification. Please try again.');
      setRetryAction(() => () => handleMarkRead(notif));
    }
  };

  const handleMarkAll = async () => {
    try {
      await notificationsAPI.markAllRead();
      setUnread(0);
      setItems((prev) => prev.map((x) => ({ ...x, is_read: true })));
      setError(null);
      setRetryAction(null);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to mark notifications as read. Please try again.');
      setRetryAction(() => handleMarkAll);
    }
  };

  return (
    <div className="relative" ref={panelRef}>
      <button
        type="button"
        onClick={() => {
          setOpen((v) => !v);
          if (!open) fetchNotifications(true);
        }}
        className="relative p-2 rounded-xl text-slate-600 hover:text-forest-900 hover:bg-slate-100 transition-colors"
        aria-label="Notifications"
      >
        <Bell className="w-5 h-5" />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-emerald-600 text-white text-[10px] font-bold flex items-center justify-center">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl bg-white border border-slate-200 shadow-xl z-50 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between bg-slate-50">
            <span className="text-sm font-semibold text-slate-900">Notifications</span>
            {unread > 0 && (
              <button
                type="button"
                onClick={handleMarkAll}
                className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 hover:text-emerald-800"
              >
                <CheckCheck className="w-3.5 h-3.5" />
                Mark all read
              </button>
            )}
          </div>
          {error && (
            <div role="alert" aria-live="polite" className="flex items-center justify-between gap-3 border-b border-rose-100 bg-rose-50 px-4 py-2 text-xs text-rose-800">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => retryAction?.()}
                className="shrink-0 font-semibold underline"
              >
                Retry
              </button>
            </div>
          )}
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
            {loading && items.length === 0 ? (
              <p className="p-6 text-center text-sm text-slate-500">Loading notifications…</p>
            ) : items.length === 0 ? (
              <p className="p-6 text-center text-sm text-slate-500">No notifications yet.</p>
            ) : (
              items.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => handleMarkRead(n)}
                  className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                    !n.is_read ? 'bg-emerald-50/40' : 'bg-white'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-semibold text-slate-900">{n.title}</p>
                    {!n.is_read && <span className="w-2 h-2 rounded-full bg-emerald-500 mt-1 shrink-0" />}
                  </div>
                  <p className="text-xs text-slate-600 mt-0.5 line-clamp-2">{n.message}</p>
                  <p className="text-[10px] text-slate-400 mt-1">
                    {n.created_at ? new Date(n.created_at).toLocaleString() : ''}
                  </p>
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
