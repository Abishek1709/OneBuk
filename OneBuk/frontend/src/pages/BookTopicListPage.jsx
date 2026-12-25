import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import TextbookTimelineMap from '../components/TextbookTimelineMap';

export default function BookTopicListPage() {
  const { bookId } = useParams();
  const navigate = useNavigate();

  return (
    <div style={{ minHeight: '100vh', background: 'var(--ob-bg-main, #0A0E17)' }}>
      <TextbookTimelineMap 
        bookId={bookId} 
        onBack={() => navigate('/')} 
      />
    </div>
  );
}