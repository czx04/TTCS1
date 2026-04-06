import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAppState } from '../state';

export default function LoginPage() {
  const [email, setEmail] = useState('demo@ttcs.vn');
  const [password, setPassword] = useState('demo123');
  const [error, setError] = useState('');
  const { login } = useAppState();
  const navigate = useNavigate();

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!email.trim() || !password.trim()) {
      setError('Vui lòng nhập đầy đủ email và mật khẩu.');
      return;
    }
    login();
    navigate('/documents');
  };

  return (
    <div className="login-screen">
      <div className="login-card">
        <h1>Đăng nhập hệ thống so sánh văn bản</h1>
        <p>Frontend đang chạy mock cứng để chờ backend tích hợp API.</p>
        <form onSubmit={handleSubmit} className="login-form">
          <label>Email</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" />
          <label>Mật khẩu</label>
          <input
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            type="password"
          />
          {error ? <p className="error-text">{error}</p> : null}
          <button className="primary-btn" type="submit">
            Đăng nhập
          </button>
        </form>
      </div>
    </div>
  );
}
