
import { useEffect, useState } from 'react'
import {
  LayoutDashboard,
  Building2,
  Package,
  ShoppingCart,
  ArrowLeftRight,
  ClipboardList,
  TrendingDown,
  RefreshCw,
  LogOut,
} from 'lucide-react'
import api from './api'
import './App.css'

const today = new Date().toISOString().slice(0, 10)

const emptyPurchase = {
  quantity: '',
  purchase_date: today,
  reference_number: '',
  base: '',
  equipment: '',
}

const emptyTransfer = {
  reference_number: '',
  source_base: '',
  destination_base: '',
  equipment: '',
  quantity: '',
}

const emptyAssignment = {
  assigned_to: '',
  quantity: '',
  assigned_date: today,
  base: '',
  equipment: '',
}

const emptyExpenditure = {
  quantity: '',
  expenditure_date: today,
  reason: '',
  base: '',
  equipment: '',
}

function Field({ label, children }) {
  return (
    <label className="form-field">
      {label}
      {children}
    </label>
  )
}

function PageTitle({ title, subtitle }) {
  return (
    <div className="section-heading">
      <div>
        <h2>{title}</h2>
        <p>{subtitle}</p>
      </div>
    </div>
  )
}

function BaseOptions({ bases }) {
  return (
    <>
      <option value="">Select base</option>
      {bases.map((base) => (
        <option key={base.id} value={base.id}>
          {base.name}
        </option>
      ))}
    </>
  )
}

function EquipmentOptions({ equipment }) {
  return (
    <>
      <option value="">Select equipment</option>
      {equipment.map((item) => (
        <option key={item.id} value={item.id}>
          {item.name}
        </option>
      ))}
    </>
  )
}

function App() {
  const [activePage, setActivePage] = useState('Dashboard')

  const [isAuthenticated, setIsAuthenticated] = useState(
    () => Boolean(sessionStorage.getItem('auth'))
  )
  const [loginUsername, setLoginUsername] = useState('')
  const [loginPassword, setLoginPassword] = useState('')
  const [loginError, setLoginError] = useState('')
  const [loginLoading, setLoginLoading] = useState(false)

  const [stock, setStock] = useState([])
  const [bases, setBases] = useState([])
  const [equipment, setEquipment] = useState([])
  const [purchases, setPurchases] = useState([])
  const [transfers, setTransfers] = useState([])
  const [assignments, setAssignments] = useState([])
  const [expenditures, setExpenditures] = useState([])

  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')
  const [filterBase, setFilterBase] = useState('')
  const [filterType, setFilterType] = useState('')

  const [purchaseForm, setPurchaseForm] = useState(emptyPurchase)
  const [transferForm, setTransferForm] = useState(emptyTransfer)
  const [assignmentForm, setAssignmentForm] = useState(emptyAssignment)
  const [expenditureForm, setExpenditureForm] = useState(emptyExpenditure)

  const menu = [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'Bases', icon: Building2 },
    { name: 'Equipment', icon: Package },
    { name: 'Purchases', icon: ShoppingCart },
    { name: 'Transfers', icon: ArrowLeftRight },
    { name: 'Assignments', icon: ClipboardList },
    { name: 'Expenditures', icon: TrendingDown },
  ]

  async function handleLogin(event) {
    event.preventDefault()
    setLoginError('')
    setLoginLoading(true)

    try {
      const credentials = btoa(`${loginUsername.trim()}:${loginPassword}`)
      sessionStorage.setItem('auth', credentials)

      await api.get('bases/')

      setIsAuthenticated(true)
      setLoginPassword('')
      setActivePage('Dashboard')
    } catch (err) {
      sessionStorage.removeItem('auth')
      setLoginError(
        err.response?.data?.detail ||
        'Login failed. Please check your username and password.'
      )
    } finally {
      setLoginLoading(false)
    }
  }

  function handleLogout() {
    sessionStorage.removeItem('auth')
    setIsAuthenticated(false)
    setLoginUsername('')
    setLoginPassword('')
    setLoginError('')
    setError('')
    setSuccess('')
    setActivePage('Dashboard')
  }

  async function loadCommonData() {
    const [baseResponse, equipmentResponse] = await Promise.all([
      api.get('bases/'),
      api.get('equipment/'),
    ])
    setBases(baseResponse.data)
    setEquipment(equipmentResponse.data)
  }

  async function loadDashboard() {
    const params = {}
    if (fromDate) params.start_date = fromDate
    if (toDate) params.end_date = toDate

    const response = await api.get('stock-summary/', { params })
    setStock(response.data)
  }

  async function loadBases() {
    const response = await api.get('bases/')
    setBases(response.data)
  }

  async function loadEquipment() {
    const response = await api.get('equipment/')
    setEquipment(response.data)
  }

  async function loadPurchases() {
    const response = await api.get('purchases/')
    setPurchases(response.data)
  }

  async function loadTransfers() {
    const response = await api.get('transfers/')
    setTransfers(response.data)
  }

  async function loadAssignments() {
    const response = await api.get('assignments/')
    setAssignments(response.data)
  }

  async function loadExpenditures() {
    const response = await api.get('expenditures/')
    setExpenditures(response.data)
  }

  async function loadPage() {
    if (!isAuthenticated) return

    setLoading(true)
    setError('')
    setSuccess('')

    try {
      if (activePage === 'Dashboard') {
        await Promise.all([loadDashboard(), loadCommonData()])
      } else if (activePage === 'Bases') {
        await loadBases()
      } else if (activePage === 'Equipment') {
        await loadEquipment()
      } else if (activePage === 'Purchases') {
        await Promise.all([loadPurchases(), loadCommonData()])
      } else if (activePage === 'Transfers') {
        await Promise.all([loadTransfers(), loadCommonData()])
      } else if (activePage === 'Assignments') {
        await Promise.all([loadAssignments(), loadCommonData()])
      } else if (activePage === 'Expenditures') {
        await Promise.all([loadExpenditures(), loadCommonData()])
      }
    } catch (err) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Unable to load data. Check the API connection.'
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthenticated) {
      loadPage()
    }
  }, [activePage, isAuthenticated])

  async function refreshDashboard() {
    setLoading(true)
    setError('')
    try {
      await loadDashboard()
    } catch (err) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Unable to refresh dashboard.'
      )
    } finally {
      setLoading(false)
    }
  }

  function resetFilters() {
    setFromDate('')
    setToDate('')
    setFilterBase('')
    setFilterType('')
    api.get('stock-summary/')
      .then((response) => setStock(response.data))
      .catch(() => setError('Unable to reset dashboard filters.'))
  }

  const filteredStock = stock.filter((item) => {
    const matchesBase =
      !filterBase || String(item.base_id) === String(filterBase)

    const equipmentItem = equipment.find(
      (entry) => String(entry.id) === String(item.equipment_id)
    )

    const matchesType =
      !filterType || equipmentItem?.equipment_type === filterType

    return matchesBase && matchesType
  })

  const totalOpening = filteredStock.reduce(
    (sum, item) => sum + Number(item.opening_balance || 0), 0
  )
  const totalClosing = filteredStock.reduce(
    (sum, item) => sum + Number(item.closing_balance || 0), 0
  )
  const totalAssigned = filteredStock.reduce(
    (sum, item) => sum + Number(item.assigned || 0), 0
  )
  const totalAvailable = filteredStock.reduce(
    (sum, item) => sum + Number(item.available_stock || 0), 0
  )

  async function handleSubmit(event, endpoint, data, reset, message, reload) {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    setSuccess('')

    try {
      await api.post(endpoint, data)
      setSuccess(message)
      reset()
      await reload()
    } catch (err) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : 'Unable to save the record.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  async function submitPurchase(event) {
    const data = {
      ...purchaseForm,
      quantity: Number(purchaseForm.quantity),
      base: Number(purchaseForm.base),
      equipment: Number(purchaseForm.equipment),
      recorded_by: 1,
    }

    handleSubmit(
      event,
      'purchases/',
      data,
      () => setPurchaseForm(emptyPurchase),
      'Purchase saved successfully.',
      loadPurchases
    )
  }

  async function submitTransfer(event) {
    const data = {
      reference_number: transferForm.reference_number,
      source_base: Number(transferForm.source_base),
      destination_base: Number(transferForm.destination_base),
      created_by: 1,
      items: [
        {
          equipment: Number(transferForm.equipment),
          quantity: Number(transferForm.quantity),
        },
      ],
    }

    handleSubmit(
      event,
      'transfers/',
      data,
      () => setTransferForm(emptyTransfer),
      'Transfer created successfully.',
      loadTransfers
    )
  }

  async function submitAssignment(event) {
    const data = {
      assigned_to: assignmentForm.assigned_to,
      quantity: Number(assignmentForm.quantity),
      returned_quantity: 0,
      assigned_date: assignmentForm.assigned_date,
      returned_date: null,
      status: 'ACTIVE',
      base: Number(assignmentForm.base),
      equipment: Number(assignmentForm.equipment),
      assigned_by: 1,
    }

    handleSubmit(
      event,
      'assignments/',
      data,
      () => setAssignmentForm(emptyAssignment),
      'Assignment saved successfully.',
      loadAssignments
    )
  }

  async function submitExpenditure(event) {
    const data = {
      ...expenditureForm,
      quantity: Number(expenditureForm.quantity),
      base: Number(expenditureForm.base),
      equipment: Number(expenditureForm.equipment),
      recorded_by: 1,
    }

    handleSubmit(
      event,
      'expenditures/',
      data,
      () => setExpenditureForm(emptyExpenditure),
      'Expenditure saved successfully.',
      loadExpenditures
    )
  }

  async function transferAction(id, action) {
    setError('')
    setSuccess('')
    try {
      await api.post(`transfers/${id}/${action}/`)
      setSuccess(`Transfer ${action} successful.`)
      await Promise.all([loadTransfers(), loadDashboard()])
    } catch (err) {
      setError(
        err.response?.data
          ? JSON.stringify(err.response.data)
          : `Unable to ${action} transfer.`
      )
    }
  }

  function renderDashboard() {
    return (
      <>
        <PageTitle
          title="Dashboard"
          subtitle="Monitor assets, stock movements and base inventory."
        />

        <div className="content-card">
          <div className="section-heading">
            <h3>Dashboard Filters</h3>
          </div>

          <div className="data-form">
            <Field label="From Date">
              <input
                type="date"
                value={fromDate}
                onChange={(e) => setFromDate(e.target.value)}
              />
            </Field>

            <Field label="To Date">
              <input
                type="date"
                value={toDate}
                min={fromDate || undefined}
                onChange={(e) => setToDate(e.target.value)}
              />
            </Field>

            <Field label="Military Base">
              <select
                value={filterBase}
                onChange={(e) => setFilterBase(e.target.value)}
              >
                <option value="">All Bases</option>
                {bases.map((base) => (
                  <option key={base.id} value={base.id}>
                    {base.name}
                  </option>
                ))}
              </select>
            </Field>

            <Field label="Equipment Type">
              <select
                value={filterType}
                onChange={(e) => setFilterType(e.target.value)}
              >
                <option value="">All Equipment Types</option>
                <option value="VEHICLE">Vehicle</option>
                <option value="WEAPON">Weapon</option>
                <option value="AMMUNITION">Ammunition</option>
              </select>
            </Field>

            <button
              type="button"
              className="primary-button"
              onClick={refreshDashboard}
              disabled={loading}
            >
              Apply Filters
            </button>

            <button
              type="button"
              className="small-button"
              onClick={resetFilters}
            >
              Reset Filters
            </button>
          </div>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <p>Opening Stock</p>
            <h2>{totalOpening}</h2>
          </div>
          <div className="stat-card">
            <p>Closing Stock</p>
            <h2>{totalClosing}</h2>
          </div>
          <div className="stat-card">
            <p>Assigned</p>
            <h2>{totalAssigned}</h2>
          </div>
          <div className="stat-card">
            <p>Available Stock</p>
            <h2>{totalAvailable}</h2>
          </div>
        </div>

        <div className="content-card">
          <div className="section-heading">
            <h3>Stock Summary</h3>
            <button
              className="small-button"
              onClick={refreshDashboard}
              type="button"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Base</th>
                  <th>Equipment</th>
                  <th>Opening</th>
                  <th>Purchases</th>
                  <th>Transfers In</th>
                  <th>Transfers Out</th>
                  <th>Expenditures</th>
                  <th>Net Movement</th>
                  <th>Closing</th>
                  <th>Assigned</th>
                  <th>Available</th>
                </tr>
              </thead>
              <tbody>
                {filteredStock.length ? (
                  filteredStock.map((item, index) => (
                    <tr key={`${item.base_id}-${item.equipment_id}-${index}`}>
                      <td>{item.base_name}</td>
                      <td>{item.equipment_name}</td>
                      <td>{item.opening_balance}</td>
                      <td>{item.purchases}</td>
                      <td>{item.transfers_in}</td>
                      <td>{item.transfers_out}</td>
                      <td>{item.expenditures}</td>
                      <td>{item.net_movement}</td>
                      <td>{item.closing_balance}</td>
                      <td>{item.assigned}</td>
                      <td className="available">{item.available_stock}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="11">No stock records found.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderBases() {
    return (
      <>
        <PageTitle title="Military Bases" subtitle="Registered military locations and commanders." />
        <div className="content-card">
          <h3>Base List</h3>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Base Name</th>
                  <th>Location</th>
                  <th>Commander</th>
                  <th>Created Date</th>
                </tr>
              </thead>
              <tbody>
                {bases.map((base) => (
                  <tr key={base.id}>
                    <td>{base.id}</td>
                    <td>{base.name}</td>
                    <td>{base.location}</td>
                    <td>{base.commander ? `User ID ${base.commander}` : 'Not assigned'}</td>
                    <td>{base.created_at ? new Date(base.created_at).toLocaleDateString() : '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderEquipment() {
    const vehicles = equipment.filter((item) => item.equipment_type === 'VEHICLE').length
    const weapons = equipment.filter((item) => item.equipment_type === 'WEAPON').length
    const ammunition = equipment.filter((item) => item.equipment_type === 'AMMUNITION').length

    return (
      <>
        <PageTitle title="Equipment" subtitle="View registered equipment and categories." />
        <div className="stats-grid">
          <div className="stat-card"><p>Total Equipment</p><h2>{equipment.length}</h2></div>
          <div className="stat-card"><p>Vehicles</p><h2>{vehicles}</h2></div>
          <div className="stat-card"><p>Weapons</p><h2>{weapons}</h2></div>
          <div className="stat-card"><p>Ammunition</p><h2>{ammunition}</h2></div>
        </div>
        <div className="content-card">
          <h3>Equipment List</h3>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr><th>ID</th><th>Name</th><th>Type</th><th>Description</th></tr>
              </thead>
              <tbody>
                {equipment.map((item) => (
                  <tr key={item.id}>
                    <td>{item.id}</td>
                    <td>{item.name}</td>
                    <td>{item.equipment_type}</td>
                    <td>{item.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderPurchases() {
    return (
      <>
        <PageTitle title="Purchases" subtitle="Record equipment purchases for military bases." />
        <div className="content-card">
          <h3>Add Purchase</h3>
          <form className="data-form" onSubmit={submitPurchase}>
            <Field label="Reference Number">
              <input required value={purchaseForm.reference_number} onChange={(e) => setPurchaseForm({ ...purchaseForm, reference_number: e.target.value })} />
            </Field>
            <Field label="Purchase Date">
              <input required type="date" value={purchaseForm.purchase_date} onChange={(e) => setPurchaseForm({ ...purchaseForm, purchase_date: e.target.value })} />
            </Field>
            <Field label="Base">
              <select required value={purchaseForm.base} onChange={(e) => setPurchaseForm({ ...purchaseForm, base: e.target.value })}><BaseOptions bases={bases} /></select>
            </Field>
            <Field label="Equipment">
              <select required value={purchaseForm.equipment} onChange={(e) => setPurchaseForm({ ...purchaseForm, equipment: e.target.value })}><EquipmentOptions equipment={equipment} /></select>
            </Field>
            <Field label="Quantity">
              <input required min="1" type="number" value={purchaseForm.quantity} onChange={(e) => setPurchaseForm({ ...purchaseForm, quantity: e.target.value })} />
            </Field>
            <button className="primary-button" disabled={submitting}>Save Purchase</button>
          </form>
        </div>
        <div className="content-card">
          <h3>Purchase History</h3>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>ID</th><th>Reference</th><th>Date</th><th>Base ID</th><th>Equipment ID</th><th>Quantity</th></tr></thead>
              <tbody>
                {purchases.map((item) => (
                  <tr key={item.id}><td>{item.id}</td><td>{item.reference_number}</td><td>{item.purchase_date}</td><td>{item.base}</td><td>{item.equipment}</td><td>{item.quantity}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderTransfers() {
    return (
      <>
        <PageTitle title="Transfers" subtitle="Move equipment between military bases." />
        <div className="content-card">
          <h3>Create Transfer</h3>
          <form className="data-form" onSubmit={submitTransfer}>
            <Field label="Reference Number">
              <input required value={transferForm.reference_number} onChange={(e) => setTransferForm({ ...transferForm, reference_number: e.target.value })} />
            </Field>
            <Field label="Source Base">
              <select required value={transferForm.source_base} onChange={(e) => setTransferForm({ ...transferForm, source_base: e.target.value })}><BaseOptions bases={bases} /></select>
            </Field>
            <Field label="Destination Base">
              <select required value={transferForm.destination_base} onChange={(e) => setTransferForm({ ...transferForm, destination_base: e.target.value })}><BaseOptions bases={bases} /></select>
            </Field>
            <Field label="Equipment">
              <select required value={transferForm.equipment} onChange={(e) => setTransferForm({ ...transferForm, equipment: e.target.value })}><EquipmentOptions equipment={equipment} /></select>
            </Field>
            <Field label="Quantity">
              <input required min="1" type="number" value={transferForm.quantity} onChange={(e) => setTransferForm({ ...transferForm, quantity: e.target.value })} />
            </Field>
            <button className="primary-button" disabled={submitting}>Create Transfer</button>
          </form>
        </div>
        <div className="content-card">
          <h3>Transfer History</h3>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>ID</th><th>Reference</th><th>Source</th><th>Destination</th><th>Status</th><th>Items</th><th>Actions</th></tr></thead>
              <tbody>
                {transfers.map((item) => (
                  <tr key={item.id}>
                    <td>{item.id}</td>
                    <td>{item.reference_number}</td>
                    <td>{item.source_base}</td>
                    <td>{item.destination_base}</td>
                    <td>{item.status}</td>
                    <td>{(item.items || []).map((entry) => `${entry.quantity} (Equipment ${entry.equipment})`).join(', ')}</td>
                    <td>
                      {item.status === 'PENDING' && <button className="small-button" onClick={() => transferAction(item.id, 'dispatch')}>Dispatch</button>}
                      {item.status === 'DISPATCHED' && <button className="small-button" onClick={() => transferAction(item.id, 'receive')}>Receive</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderAssignments() {
    return (
      <>
        <PageTitle title="Assignments" subtitle="Track equipment assigned to personnel." />
        <div className="content-card">
          <h3>New Assignment</h3>
          <form className="data-form" onSubmit={submitAssignment}>
            <Field label="Assigned To">
              <input required value={assignmentForm.assigned_to} onChange={(e) => setAssignmentForm({ ...assignmentForm, assigned_to: e.target.value })} />
            </Field>
            <Field label="Assignment Date">
              <input required type="date" value={assignmentForm.assigned_date} onChange={(e) => setAssignmentForm({ ...assignmentForm, assigned_date: e.target.value })} />
            </Field>
            <Field label="Base">
              <select required value={assignmentForm.base} onChange={(e) => setAssignmentForm({ ...assignmentForm, base: e.target.value })}><BaseOptions bases={bases} /></select>
            </Field>
            <Field label="Equipment">
              <select required value={assignmentForm.equipment} onChange={(e) => setAssignmentForm({ ...assignmentForm, equipment: e.target.value })}><EquipmentOptions equipment={equipment} /></select>
            </Field>
            <Field label="Quantity">
              <input required min="1" type="number" value={assignmentForm.quantity} onChange={(e) => setAssignmentForm({ ...assignmentForm, quantity: e.target.value })} />
            </Field>
            <button className="primary-button" disabled={submitting}>Save Assignment</button>
          </form>
        </div>
        <div className="content-card">
          <h3>Assignment Records</h3>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>ID</th><th>Assigned To</th><th>Base</th><th>Equipment</th><th>Quantity</th><th>Returned</th><th>Outstanding</th><th>Status</th></tr></thead>
              <tbody>
                {assignments.map((item) => (
                  <tr key={item.id}>
                    <td>{item.id}</td><td>{item.assigned_to}</td><td>{item.base}</td><td>{item.equipment}</td><td>{item.quantity}</td><td>{item.returned_quantity}</td><td>{Number(item.quantity) - Number(item.returned_quantity)}</td><td>{item.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderExpenditures() {
    return (
      <>
        <PageTitle title="Expenditures" subtitle="Record equipment consumed or expended." />
        <div className="content-card">
          <h3>Add Expenditure</h3>
          <form className="data-form" onSubmit={submitExpenditure}>
            <Field label="Expenditure Date">
              <input required type="date" value={expenditureForm.expenditure_date} onChange={(e) => setExpenditureForm({ ...expenditureForm, expenditure_date: e.target.value })} />
            </Field>
            <Field label="Base">
              <select required value={expenditureForm.base} onChange={(e) => setExpenditureForm({ ...expenditureForm, base: e.target.value })}><BaseOptions bases={bases} /></select>
            </Field>
            <Field label="Equipment">
              <select required value={expenditureForm.equipment} onChange={(e) => setExpenditureForm({ ...expenditureForm, equipment: e.target.value })}><EquipmentOptions equipment={equipment} /></select>
            </Field>
            <Field label="Quantity">
              <input required min="1" type="number" value={expenditureForm.quantity} onChange={(e) => setExpenditureForm({ ...expenditureForm, quantity: e.target.value })} />
            </Field>
            <Field label="Reason">
              <input required value={expenditureForm.reason} onChange={(e) => setExpenditureForm({ ...expenditureForm, reason: e.target.value })} />
            </Field>
            <button className="primary-button" disabled={submitting}>Save Expenditure</button>
          </form>
        </div>
        <div className="content-card">
          <h3>Expenditure History</h3>
          <div className="table-wrapper">
            <table>
              <thead><tr><th>ID</th><th>Date</th><th>Base</th><th>Equipment</th><th>Quantity</th><th>Reason</th></tr></thead>
              <tbody>
                {expenditures.map((item) => (
                  <tr key={item.id}><td>{item.id}</td><td>{item.expenditure_date}</td><td>{item.base}</td><td>{item.equipment}</td><td>{item.quantity}</td><td>{item.reason}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </>
    )
  }

  function renderPage() {
    switch (activePage) {
      case 'Dashboard': return renderDashboard()
      case 'Bases': return renderBases()
      case 'Equipment': return renderEquipment()
      case 'Purchases': return renderPurchases()
      case 'Transfers': return renderTransfers()
      case 'Assignments': return renderAssignments()
      case 'Expenditures': return renderExpenditures()
      default: return renderDashboard()
    }
  }

  if (!isAuthenticated) {
    return (
      <div style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: '#f1f5f9',
        fontFamily: 'Arial, sans-serif',
        padding: '20px',
        boxSizing: 'border-box'
      }}>
        <form onSubmit={handleLogin} style={{
          background: 'white',
          padding: '35px',
          borderRadius: '12px',
          width: '340px',
          maxWidth: '100%',
          boxShadow: '0 4px 20px rgba(0,0,0,0.1)'
        }}>
          <h2 style={{ textAlign: 'center' }}>Military AMS</h2>
          <p style={{ textAlign: 'center', color: '#64748b' }}>
            Secure Asset Management Login
          </p>

          <label style={{ display: 'block', marginTop: '22px' }}>
            Username
          </label>
          <input
            required
            autoComplete="username"
            value={loginUsername}
            onChange={(e) => setLoginUsername(e.target.value)}
            style={{
              width: '100%',
              padding: '11px',
              margin: '10px 0 18px',
              boxSizing: 'border-box'
            }}
          />

          <label style={{ display: 'block' }}>Password</label>
          <input
            required
            type="password"
            autoComplete="current-password"
            value={loginPassword}
            onChange={(e) => setLoginPassword(e.target.value)}
            style={{
              width: '100%',
              padding: '11px',
              margin: '10px 0 18px',
              boxSizing: 'border-box'
            }}
          />

          {loginError && (
            <p style={{ color: 'red', fontSize: '14px' }}>{loginError}</p>
          )}

          <button
            type="submit"
            disabled={loginLoading}
            style={{
              width: '100%',
              padding: '12px',
              background: '#1d4ed8',
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: 'pointer'
            }}
          >
            {loginLoading ? 'Logging in...' : 'Login'}
          </button>
        </form>
      </div>
    )
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <h2>Military AMS</h2>
          <p>Asset Management</p>
        </div>

        <p className="menu-title">MAIN MENU</p>

        <nav>
          {menu.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`menu-item ${activePage === name ? 'active' : ''}`}
              onClick={() => setActivePage(name)}
            >
              <Icon size={18} />
              <span>{name}</span>
            </button>
          ))}
        </nav>

        <button className="sidebar-footer" onClick={handleLogout}>
          <LogOut size={17} />
          <span>Logout</span>
        </button>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h2>{activePage}</h2>
            <p>Military Asset Management System</p>
          </div>
          <button className="small-button" onClick={loadPage}>
            <RefreshCw size={15} /> Refresh
          </button>
        </header>

        {error && <div className="error-message">{error}</div>}
        {success && <div className="message">{success}</div>}

        {loading ? (
          <p className="message">Loading data...</p>
        ) : (
          renderPage()
        )}

        <footer className="footer">
          Military Asset Management System
        </footer>
      </main>
    </div>
  )
}

export default App
