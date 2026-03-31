import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Register from './pages/Register';


function App() {
  return (
    <Router>
      <Routes>
        {/* 默认访问时跳转到注册页 */}
        <Route path="/" element={<Navigate to="/register" />} />
        <Route path="/register" element={<Register />} />
        {/* TODO: 登录页和任务页 */}
      </Routes>
    </Router>
  );
}

export default App