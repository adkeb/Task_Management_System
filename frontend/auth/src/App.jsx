import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Register from './pages/Register';
import Login from './pages/Login';

function App() {
  return (
    <Router>
      <Routes>
        {/* 默认访问时跳转到注册页 */}
        <Route path="/" element={<Navigate to="/register" />} />
        <Route path="/register" element={<Register />} />
        <Route path="/login" element={<Login />} /import React from 'react'
        import {BrowserRouter as Router, Routes, Route, Navigate} from 'react-router-dom';
        import Register from './pages/Register';
        import Login from './pages/Login';
        import ProtectedRoute from './components/ProtectedRoute';

// 临时定义的任务列表占位组件
const TasksPage = () => (
        <div className="p-8">
          <h1 className="text-2xl font-bold">任务列表（认证成功！）</h1>
          <button
            onClick={() => { localStorage.clear(); window.location.reload(); }}
            className="mt-4 px-4 py-2 bg-red-500 text-white rounded"
          >
            安全退出
          </button>
        </div>
        );

        function App() {
  return (
        <Router>
          <Routes>
            {/* 默认访问时跳转到注册页 */}
            <Route path="/" element={<Navigate to="/register" />} />
            <Route path="/register" element={<Register />} />
            <Route path="/login" element={<Login />} />
            {/* 使用守卫包裹任务页面 */}
            <Route
              path="/tasks"
              element={
                <ProtectedRoute>
                  <TasksPage />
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

>
        {/* TODO: 任务列表页等后续开发 */}
        {/* 保底路由：如果输错了地址，跳回注册或显示 404 */}
        <Route path="*" element={<Navigate to="/register" />} />
      </Routes>
    </Router>
  );
}

export default App;

