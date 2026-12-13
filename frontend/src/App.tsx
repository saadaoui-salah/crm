import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from '@/layouts/AppLayout'
import { PipelinePage } from '@/pages/PipelinePage'
import { ScrapersPage } from '@/pages/ScrapersPage'
import { EmailsPage } from '@/pages/EmailsPage'
import { InsertLeadsPage } from '@/pages/InsertLeadsPage'
import { SignaturesPage } from '@/pages/SignaturesPage'
import { TemplatesPage } from '@/pages/TemplatesPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Navigate to="/pipeline" replace />} />
          <Route path="/pipeline" element={<PipelinePage />} />
          <Route path="/scrapers" element={<ScrapersPage />} />
          <Route path="/emails" element={<EmailsPage />} />
          <Route path="/leads" element={<InsertLeadsPage />} />
          <Route path="/signatures" element={<SignaturesPage />} />
          <Route path="/templates" element={<TemplatesPage />} />
          <Route path="*" element={<Navigate to="/pipeline" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
