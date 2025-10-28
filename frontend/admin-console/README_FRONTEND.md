# Project Clover Admin Console - Frontend

React-based admin console for managing Project Clover, built with React 19, TypeScript, Vite, and Tailwind CSS with shadcn/ui components.

## Features Implemented

### Authentication
- ✅ Login page with email/password authentication
- ✅ Forgot password functionality with reset link
- ✅ JWT token-based authentication
- ✅ Automatic token refresh
- ✅ Protected routes with authentication checks
- ✅ Remember me functionality

### Dashboard
- ✅ System overview metrics (active users, queries, response times)
- ✅ Service health monitoring with real-time status
- ✅ Service performance metrics (latency p50/p95/p99, error rates)
- ✅ Auto-refresh every 30 seconds

### User Management
- ✅ User listing with pagination
- ✅ Search by name or email
- ✅ Filter by role (Admin, Developer, FC) and status (Active, Inactive, Pending)
- ✅ User actions: Activate, Deactivate, Delete
- ✅ Role and status badges with color coding

### User Profile
- ✅ View profile information
- ✅ Change password functionality with validation
- ✅ Display role, email, last login
- ✅ Lark integration info (if applicable)

### Layout & Design
- ✅ Responsive layout with Header, Sidebar, and Footer
- ✅ Direc branding compliance:
  - Progressive Green (#37A533) for primary actions
  - Vanguard Green (#1E651C) for hover/active states
  - Resolute Black (#111613) for text
  - Infinite White (#F9F9F9) for background
- ✅ Clean, professional design without gradients
- ✅ shadcn/ui components for consistent UI

## Tech Stack

- **Framework:** React 19
- **Language:** TypeScript
- **Build Tool:** Vite 7
- **Styling:** Tailwind CSS 4
- **UI Components:** shadcn/ui (Radix UI)
- **Routing:** React Router v6
- **State Management:** React Context API
- **HTTP Client:** Native Fetch API
- **Form Handling:** React Hook Form + Zod
- **Icons:** Lucide React

## Project Structure

```
frontend/admin-console/
├── src/
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Header.tsx         # Top header with logo and user menu
│   │   │   ├── Sidebar.tsx        # Left navigation sidebar
│   │   │   ├── Footer.tsx         # Bottom footer with branding
│   │   │   └── Layout.tsx         # Main layout wrapper
│   │   ├── ui/                    # shadcn/ui components
│   │   └── ProtectedRoute.tsx     # Route guard component
│   ├── lib/
│   │   ├── api.ts                 # API service layer
│   │   ├── auth.tsx               # Authentication context
│   │   ├── types.ts               # TypeScript type definitions
│   │   └── utils.ts               # Utility functions
│   ├── pages/
│   │   ├── LoginPage.tsx          # Login page
│   │   ├── ForgotPasswordPage.tsx # Forgot password page
│   │   ├── DashboardPage.tsx      # Dashboard/Services page
│   │   ├── UserManagementPage.tsx # User management page
│   │   └── ProfilePage.tsx        # User profile page
│   ├── App.tsx                    # Main app with routing
│   ├── main.tsx                   # App entry point
│   └── index.css                  # Global styles with Direc branding
├── .env                           # Environment variables
├── .env.example                   # Environment variables template
├── package.json                   # Dependencies
├── tsconfig.json                  # TypeScript configuration
└── vite.config.ts                 # Vite configuration
```

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Backend API running on `http://localhost:7010` (configurable via .env)

### Installation

1. Navigate to the frontend directory:
   ```bash
   cd frontend/admin-console
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Configure environment variables:
   ```bash
   cp .env.example .env
   ```

   Edit `.env` to set your backend API URL:
   ```
   VITE_API_BASE_URL=http://localhost:7010
   ```

### Development

Start the development server:
```bash
npm run dev
```

The application will be available at `http://localhost:5173`

### Building for Production

Build the application:
```bash
npm run build
```

Preview the production build:
```bash
npm run preview
```

## API Integration

The frontend communicates with the backend admin API at `/api` endpoints:

### Authentication Endpoints
- `POST /api/auth/login` - User login
- `POST /api/auth/refresh` - Refresh access token
- `GET /api/auth/me` - Get current user
- `POST /api/auth/forgot-password` - Request password reset
- `POST /api/auth/reset-password` - Reset password with token
- `POST /api/auth/change-password` - Change password
- `POST /api/auth/logout` - Logout user

### User Management Endpoints
- `GET /api/users` - List users (with pagination and filters)
- `GET /api/users/:id` - Get user by ID
- `POST /api/users` - Create user
- `POST /api/users/invite` - Invite user
- `PATCH /api/users/:id` - Update user
- `POST /api/users/:id/deactivate` - Deactivate user
- `POST /api/users/:id/reactivate` - Reactivate user
- `DELETE /api/users/:id` - Delete user
- `GET /api/users/:id/activity` - Get user activity logs

### Dashboard Endpoints
- `GET /api/dashboard` - Get dashboard overview
- `GET /api/dashboard/services` - Get services status
- `GET /api/dashboard/metrics/users` - Get user metrics
- `GET /api/dashboard/metrics/queries` - Get query metrics
- `GET /api/dashboard/metrics/tests` - Get test metrics

## Authentication Flow

1. User enters email and password on login page
2. Frontend sends credentials to `/api/auth/login`
3. Backend validates credentials and returns JWT tokens
4. Frontend stores tokens in localStorage:
   - `access_token` - Short-lived token for API requests
   - `refresh_token` - Long-lived token for refreshing access
5. All authenticated requests include `Authorization: Bearer <access_token>` header
6. If access token expires, frontend automatically refreshes using refresh token
7. Protected routes check authentication status before rendering

## Direc Branding Compliance

The application follows Direc Business Technologies branding guidelines:

### Color Palette
- **Primary:** Progressive Green `#37A533` (oklch(0.58 0.15 145))
- **Primary Hover:** Vanguard Green `#1E651C` (oklch(0.38 0.12 145))
- **Text:** Resolute Black `#111613` (oklch(0.12 0.01 150))
- **Background:** Infinite White `#F9F9F9` (oklch(0.98 0 0))

### Typography
- Headings: System font stack (fallback for Panton)
- Body: System font stack (fallback for Quicksand)

### Design Principles
- ✅ 70% Infinite White / 15% Resolute Black or Vanguard Green / 15% Progressive Green ratio
- ✅ No gradients
- ✅ Clean, professional design
- ✅ Direc logo in footer

## Available Pages

### Public Pages
- `/login` - Login page
- `/forgot-password` - Forgot password page

### Protected Pages
- `/` - Dashboard (system overview and service health)
- `/services` - Services monitoring (same as dashboard)
- `/users` - User management
- `/profile` - User profile with password change

## Common Development Tasks

### Adding a New Page

1. Create page component in `src/pages/`:
   ```tsx
   export function NewPage() {
     return <div>New Page Content</div>;
   }
   ```

2. Add route in `src/App.tsx`:
   ```tsx
   <Route
     path="/new-page"
     element={
       <ProtectedRoute>
         <Layout>
           <NewPage />
         </Layout>
       </ProtectedRoute>
     }
   />
   ```

3. Add navigation link in `src/components/layout/Sidebar.tsx`

### Adding a New shadcn Component

Install component using shadcn CLI:
```bash
npx shadcn@latest add <component-name>
```

Example:
```bash
npx shadcn@latest add toast
```

### Adding a New API Endpoint

1. Add TypeScript types in `src/lib/types.ts`
2. Add API function in `src/lib/api.ts`
3. Use in components:
   ```tsx
   import { myApi } from "@/lib/api";

   const data = await myApi.myFunction();
   ```

## Troubleshooting

### API Connection Issues
- Verify backend is running on the configured URL
- Check CORS configuration in backend
- Verify `.env` file has correct `VITE_API_BASE_URL`

### Authentication Issues
- Clear localStorage: `localStorage.clear()`
- Check backend JWT configuration
- Verify tokens are not expired

### Build Issues
- Delete `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Clear Vite cache: `rm -rf node_modules/.vite`

## Future Enhancements

- [ ] User invitation modal
- [ ] User edit dialog
- [ ] Document management page
- [ ] API key management page
- [ ] Audit log viewer
- [ ] Real-time notifications
- [ ] User activity dashboard
- [ ] Export functionality

## Support

For issues or questions:
- Check the main project documentation in `/docs`
- Review the SRS document: `docs/[SRS]ProjectClover.md`
- Contact: Jomar Talambayan (Research & Development)

---

**Version:** 2.1.0
**Last Updated:** October 28, 2025
**Direc Business Technologies Inc.**
