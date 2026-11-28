import { useState, useEffect, useRef, useCallback } from 'react';
import { DraftRepository } from '../services/DraftRepository';

function getStoredUsername() {
  try {
    const u = JSON.parse(localStorage.getItem('gl_user') || '{}');
    return u.username || 'anonymous';
  } catch {
    return 'anonymous';
  }
}

/**
 * Hook to persist and restore form drafts in IndexedDB.
 * Debounced 2000ms on change; survives refresh and re-auth.
 *
 * @param {string} pageKey - Identifier for page/route (e.g. 'journal', 'kas_masuk', 'kas_keluar')
 * @param {string} formId - Identifier for form within page (default: 'default')
 */
export function useDraft(pageKey, formId = 'default') {
  const [data, setData] = useState(null);
  const [needsRestore, setNeedsRestore] = useState(false);
  const [lastSavedAt, setLastSavedAt] = useState(null);

  const username = getStoredUsername();
  const draftKey = `${username}::${pageKey}::${formId}`;

  const debounceTimerRef = useRef(null);

  useEffect(() => {
    let isMounted = true;
    async function loadInitialDraft() {
      try {
        const record = await DraftRepository.getItem(draftKey);
        if (isMounted && record && record.data) {
          setData(record.data);
          setLastSavedAt(record.updated_at);
          setNeedsRestore(true);
        }
      } catch (err) {
        console.warn('Gagal membaca draf lokal:', err);
      }
    }
    loadInitialDraft();

    return () => {
      isMounted = false;
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
      }
    };
  }, [draftKey]);

  const saveDraft = useCallback((formData) => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    debounceTimerRef.current = setTimeout(async () => {
      try {
        const now = Date.now();
        await DraftRepository.setItem({
          key: draftKey,
          username,
          page_key: pageKey,
          form_id: formId,
          data: formData,
          updated_at: now,
        });
        setLastSavedAt(now);
      } catch (err) {
        console.warn('Gagal menyimpan draf lokal:', err);
      }
    }, 2000);
  }, [draftKey, username, pageKey, formId]);

  const clearDraft = useCallback(async () => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
      debounceTimerRef.current = null;
    }
    try {
      await DraftRepository.deleteItem(draftKey);
    } catch (err) {
      console.warn('Gagal menghapus draf lokal:', err);
    }
    setData(null);
    setNeedsRestore(false);
    setLastSavedAt(null);
  }, [draftKey]);

  const dismissRestore = useCallback(() => {
    setNeedsRestore(false);
  }, []);

  return {
    data,
    needsRestore,
    lastSavedAt,
    saveDraft,
    clearDraft,
    dismissRestore,
  };
}
