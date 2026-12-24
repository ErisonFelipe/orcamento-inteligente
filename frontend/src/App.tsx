import { Navigate, Route, Routes } from "react-router-dom"

import { AppLayout } from "@/components/layout/app-layout"
import { CategoriesPage } from "@/pages/categories"
import { DashboardPage } from "@/pages/dashboard"
import { SettingsPage } from "@/pages/settings"
import { TransactionsPage } from "@/pages/transactions"
import { InvestmentsPage } from "@/pages/investments"
import { WealthPage } from "@/pages/wealth"
import { BudgetsPage } from "@/pages/budgets"
import { SimulatorPage } from "@/pages/simulator"
import { OrganizePage } from "@/pages/organize"
import { ImportPage } from "@/pages/import"
import { CalendarPage } from "@/pages/calendar"

function App() {
  return (
    <AppLayout>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/transactions" element={<TransactionsPage />} />
        <Route path="/organize" element={<OrganizePage />} />
        <Route path="/import" element={<ImportPage />} />
        <Route path="/calendar" element={<CalendarPage />} />
        <Route path="/investments" element={<InvestmentsPage />} />
        <Route path="/wealth" element={<WealthPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/budgets" element={<BudgetsPage />} />
        <Route path="/simulator" element={<SimulatorPage />} />
        <Route path="/categories" element={<CategoriesPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </AppLayout>
  )
}

export default App