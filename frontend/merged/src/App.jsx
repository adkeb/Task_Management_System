import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Register from './pages/Register';
import Login from './pages/Login';
import TasksPage from './pages/TasksPage';
import PanoramaPage from './pages/PanoramaPage';
import ProtectedRoute from './components/ProtectedRoute';
import ProfilePage from './pages/ProfilePage';
import TeamsPage from './pages/TeamsPage';
import TeamSpacePage from './pages/TeamSpacePage';

function App() {
  return (
    <Router>
      <Routes>
        {/* 默认访问时跳转到注册页 */}
        <Route path="/" element={<Navigate to="/register" />} />
        <Route path="/register" element={<Register />} />
        <Route path="/login" element={<Login />} />
        {/* 任务管理页 */}
        <Route
          path="/tasks"
          element={
            <ProtectedRoute>
              <TasksPage />
            </ProtectedRoute>
          }
        />
        {/* 全景视图页：独立路径并包裹守卫 */}
        <Route
          path="/panorama"
          element={
            <ProtectedRoute>
              <PanoramaPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />
        {/* 我的团队页 */}
        <Route
          path="/teams"
          element={
            <ProtectedRoute>
              <TeamsPage />
            </ProtectedRoute>
          }
        />
        {/* 团队空间页 */}
        <Route
          path="/teams/:teamId"
          element={
            <ProtectedRoute>
              <TeamSpacePage />
            </ProtectedRoute>
          }
        />
        {/* 保底路由：如果输错了地址，跳回注册或显示 404 */}
        <Route path="*" element={<Navigate to="/register" />} />
      </Routes>
    </Router>
  );
}

export default App;

