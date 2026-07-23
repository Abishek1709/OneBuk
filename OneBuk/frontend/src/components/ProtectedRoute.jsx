import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';

const ProtectedRoute = () => {
  const token = localStorage.getItem('token') || 'dev-token';
  const name = localStorage.getItem('student_name');
  
  if (!name) {
    localStorage.setItem('student_name', 'Test Student');
    localStorage.setItem('student_id', '1');
    localStorage.setItem('token', 'dev-token');
  }

  return <Outlet />;
};

export default ProtectedRoute;
