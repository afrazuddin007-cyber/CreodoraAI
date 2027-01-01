
import { useState } from "react";
import "./App.css";

const menu = [
  { name: "Overview", icon: "⌂" },
  { name: "My Credentials", icon: "▤" },
  { name: "Verify Document", icon: "✓" },
  { name: "Share & Privacy", icon: "◇" },
  { name: "Verification History", icon: "◷" },
];
const institutionMenu = [
  { name: "Overview", icon: "⌂" },
  { name: "Verification Queue", icon: "◷" },
];
const employerMenu = [
  { name: "Overview", icon: "⌂" },
  { name: "Candidate Search", icon: "⌕" },
];
const credentials = [
  { id: "CR-1024", name: "B.Tech Degree Certificate", issuer: "ABC Institute of Technology", date: "Dec 18, 2026", status: "Verified", type: "Degree" },
  { id: "CR-1025", name: "12th Grade Marksheet", issuer: "State Board", date: "Dec 14, 2026", status: "Verified", type: "Marksheet" },
  { id: "CR-1026", name: "Internship Completion Certificate", issuer: "TechNova Solutions", date: "Dec 10, 2026", status: "Pending", type: "Certificate" },
  { id: "CR-1027", name: "Data Analytics Course Certificate", issuer: "Online Learning Platform", date: "Dec 05, 2026", status: "Verified", type: "Certificate" },
];

function App() {
  const [active, setActive] = useState("Overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [role, setRole] = useState("Student");
  const [profileName, setProfileName] = useState("Your Name");
  const [profileEmail, setProfileEmail] = useState("ananya@example.com");
  const [profilePhone, setProfilePhone] = useState("");
  const [institutionRequests, setInstitutionRequests] = useState([
  {
    id: "REQ-101",
    student: "Rahul Sharma",
    document: "B.Tech Degree Certificate",
    submitted: "Dec 26, 2026",
    status: "Pending",
  },
  {
    id: "REQ-102",
    student: "Priya Reddy",
    document: "12th Grade Marksheet",
    submitted: "Dec 25, 2026",
    status: "Pending",
  },
  {
    id: "REQ-103",
    student: "Arjun Kumar",
    document: "Internship Certificate",
    submitted: "Dec 24, 2026",
    status: "Approved",
  },
]);
const [employerCandidates] = useState([
  {
    id: "CAN-201",
    name: "Rahul Sharma",
    document: "B.Tech Degree Certificate",
    institution: "ABC Institute of Technology",
    sharedOn: "Dec 26, 2026",
    status: "Verified",
  },
  {
    id: "CAN-202",
    name: "Priya Reddy",
    document: "12th Grade Marksheet",
    institution: "State Board",
    sharedOn: "Dec 25, 2026",
    status: "Pending",
  },
  {
    id: "CAN-203",
    name: "Arjun Kumar",
    document: "Internship Certificate",
    institution: "TechNova Solutions",
    sharedOn: "Dec 24, 2026",
    status: "Verified",
  },
]);

const [employerSearch, setEmployerSearch] = useState("");
const [showNotifications, setShowNotifications] = useState(false);
const [showHelp, setShowHelp] = useState(false);
const [showSupportForm, setShowSupportForm] = useState(false);
const [supportMessage, setSupportMessage] = useState("");


const [notificationsByRole, setNotificationsByRole] = useState({
  Student: [
    {
      id: 1,
      title: "Credential verification completed",
      message: "Your B.Tech Degree Certificate has been marked as verified.",
      time: "Today · 10:30 AM",
      read: false,
      type: "success",
    },
    {
      id: 2,
      title: "Verification pending",
      message: "Your internship certificate is awaiting issuer confirmation.",
      time: "Today · 09:15 AM",
      read: false,
      type: "warning",
    },
    {
      id: 3,
      title: "Credential shared",
      message: "Your credential access was shared with an employer.",
      time: "Yesterday · 04:15 PM",
      read: true,
      type: "info",
    },
  ],

  Institution: [
    {
      id: 1,
      title: "New verification request",
      message: "Rahul Sharma submitted a B.Tech Degree Certificate for review.",
      time: "Today · 10:30 AM",
      read: false,
      type: "info",
    },
    {
      id: 2,
      title: "Review pending",
      message: "Priya Reddy's marksheet is waiting for your approval.",
      time: "Today · 09:15 AM",
      read: false,
      type: "warning",
    },
    {
      id: 3,
      title: "Verification approved",
      message: "Arjun Kumar's internship certificate was approved.",
      time: "Yesterday · 04:15 PM",
      read: true,
      type: "success",
    },
  ],

  Employer: [
    {
      id: 1,
      title: "New candidate credential",
      message: "Rahul Sharma has shared a verified degree certificate.",
      time: "Today · 10:30 AM",
      read: false,
      type: "info",
    },
    {
      id: 2,
      title: "Verification completed",
      message: "Arjun Kumar's internship certificate is verified.",
      time: "Today · 09:15 AM",
      read: false,
      type: "success",
    },
    {
      id: 3,
      title: "Credential access updated",
      message: "A candidate's shared credential information was updated.",
      time: "Yesterday · 04:15 PM",
      read: true,
      type: "warning",
    },
  ],
});

const notifications = notificationsByRole[role];

const setNotifications = (updater) => {
  setNotificationsByRole((previous) => ({
    ...previous,
    [role]:
      typeof updater === "function"
        ? updater(previous[role])
        : updater,
  }));
};

const unreadCount = notifications.filter(
  (notification) => !notification.read
).length;
  const [search, setSearch] = useState("");
  const [showUpload, setShowUpload] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [verificationMessage, setVerificationMessage] = useState("");
  const [verificationResult, setVerificationResult] = useState(null);
  const [statusFilter, setStatusFilter] = useState("All");
  const [sharedFields, setSharedFields] = useState([
  "Name",
  "Degree",
  "Institution"
  ]);
  const [permissions, setPermissions] = useState([
  {
    id: 1,
    name: "ABC Institute of Technology",
    document: "Degree Certificate",
    expiresOn: "",
  },
  {
    id: 2,
    name: "TechNova Solutions",
    document: "Internship Certificate",
    expiresOn: "",
  },
]);

  const filtered = credentials.filter((item) =>
    item.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="app-shell">
      {sidebarOpen && (
  <button
    className="sidebar-overlay"
    aria-label="Close navigation menu"
    onClick={() => setSidebarOpen(false)}
  />
)}
      <aside className={sidebarOpen ? "sidebar sidebar-open" : "sidebar"}>
        <div className="brand">
          <div className="brand-logo">C</div>
          <div>
            <h2>CredShield<span>AI</span></h2>
            <small>TRUST • VERIFY • PROTECT</small>
          </div>
        </div>

        <div className="profile">
          <div className="avatar">AR</div>
          <div>
            <strong>{profileName}</strong>
            <small>{role} Account</small>
          </div>
          <span className="online-dot"></span>
        </div>
        <select
  className="role-switcher"
  value={role}
   onChange={(e) => {
  setRole(e.target.value);
  setActive("Overview");
  setShowNotifications(false);
}}
>
  <option value="Student">Student Workspace</option>
  <option value="Institution">Institution Workspace</option>
  <option value="Employer">Employer Workspace</option>
</select>

        <p className="menu-label">WORKSPACE</p>

        <nav>
          {(role === "Institution"
  ? institutionMenu
  : role === "Employer"
  ? employerMenu
  : menu
).map((item) => (
            <button
              key={item.name}
              className={active === item.name ? "nav-item active" : "nav-item"}
              onClick={() => {
  setActive(item.name);
  setSidebarOpen(false);
}}
            >
              <span>{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <span>✦</span>
            <strong>Need assistance?</strong>
            <p>We're here to help you verify securely.</p>
            <button onClick={() => alert("Support section coming soon")}>Get Support ↗</button>
          </div>
          <button className="settings" onClick={() => setActive("Settings")}>⚙ Settings</button>
          <div className="sidebar-footer">© 2026 CredShield AI</div>
        </div>
      </aside>

      <main className="main-content">
      <button
  className="mobile-menu-btn"
  onClick={() => setSidebarOpen(!sidebarOpen)}
  aria-label="Toggle navigation menu"
>
  ☰
</button>
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> {active}</div>
          <div className="top-actions">
            <button
  className="icon-btn notification-bell"
  aria-label="Notifications"
  onClick={() => setShowNotifications((current) => !current)}
>
  ♧
  {unreadCount > 0 && (
    <span className="notification-count">{unreadCount}</span>
  )}
</button>
            <button
  className="icon-btn"
  aria-label="Help"
  onClick={() => {
    setShowHelp(!showHelp);
    setShowNotifications(false);
  }}
>
  ?
</button>
            <div className="top-avatar">AR</div>
            <div className="user-info">
              <strong>{profileName}</strong>
              <small>{role}</small>
            </div>
          </div>
        </header>
        {showNotifications && (
  <div className="notification-panel">
    <div className="notification-heading">
      <div>
        <h3>Notifications</h3>
        <p>{unreadCount} unread notifications</p>
      </div>

      <button
        className="text-btn"
        onClick={() =>
          setNotifications((current) =>
            current.map((item) => ({ ...item, read: true }))
          )
        }
      >
        Mark all as read
      </button>

      <button
        className="notification-close"
        onClick={() => setShowNotifications(false)}
      >
        ×
      </button>
    </div>

    <div className="notification-list">
      {notifications.map((item) => (
        <div
          className={`notification-item ${item.read ? "read" : "unread"}`}
          key={item.id}
        >
          <span className={`notification-dot ${item.type}`}>
            {item.type === "success" ? "✓" : item.type === "warning" ? "◷" : "●"}
          </span>

          <div className="notification-content">
            <strong>{item.title}</strong>
            <p>{item.message}</p>
            <small>{item.time}</small>

            {!item.read && (
              <button
                className="text-btn mark-read-btn"
                onClick={() =>
                  setNotifications((current) =>
                    current.map((notification) =>
                      notification.id === item.id
                        ? { ...notification, read: true }
                        : notification
                    )
                  )
                }
              >
                Mark as read
              </button>
            )}
          </div>
        </div>
      ))}

      {notifications.length === 0 && (
        <p className="empty">You're all caught up!</p>
      )}
    </div>
  </div>
)}
        {showHelp && (
  <div className="notification-panel">
    <div className="notification-heading">
      <div>
        <h3>Help & Support</h3>
        <p>How can we help you?</p>
      </div>

      <button
        className="text-btn"
        onClick={() => setShowHelp(false)}
      >
        ✕
      </button>
    </div>

    <div className="notification-list">
      <div className="notification-item">
        <div className="notification-content">
          <strong>How Credora works</strong>
          <p>Manage, verify and securely share your digital credentials.</p>
        </div>
      </div>

 {role === "Student" && (
  <div className="notification-item">
    <div className="notification-content">
      <strong>Student Help</strong>
      <p>Upload your credentials, track verification status, and manage sharing permissions.</p>
    </div>
  </div>
)}

{role === "Institution" && (
  <div className="notification-item">
    <div className="notification-content">
      <strong>Institution Help</strong>
      <p>Review submitted credentials, verify documents, and manage student verification requests.</p>
    </div>
  </div>
)}

{role === "Employer" && (
  <div className="notification-item">
    <div className="notification-content">
      <strong>Employer Help</strong>
      <p>Search candidates, view shared credentials, and check their verification status.</p>
    </div>
  </div>
)}
<div className="notification-item">
  <div className="notification-content">
    <strong>Need more help?</strong>
    <p>Having trouble? Tell us what you need help with.</p>

    <button
      className="text-btn"
      onClick={() => setShowSupportForm(!showSupportForm)}
    >
      Contact Support →
    </button>
  </div>
</div>

{showSupportForm && (
  <div className="notification-item">
    <div className="notification-content">
      <strong>Contact Support</strong>
      <p>Describe your issue below.</p>

      <textarea
  placeholder="Enter your issue..."
  rows="4"
  required
  value={supportMessage}
  onChange={(e) => setSupportMessage(e.target.value)}
  style={{ width: "100%", marginTop: "10px" }}
/>

      <button
        className="text-btn"
        onClick={() => {
  if (!supportMessage.trim()) {
    alert("Please describe your issue first.");
    return;
  }

  alert("Support request submitted successfully! (Demo only)");
  setSupportMessage("");
  setShowSupportForm(false);
}}
      >
        Submit Request
      </button>
    </div>
  </div>
)}
    </div>
  </div>
)}
        <section className="page-content">
        {role === "Employer" && active !== "Settings" ? (
  active === "Candidate Search" ? (
    <div className="credentials-full-page">
      <div className="welcome-row">
        <div>
          <p className="eyebrow">EMPLOYER WORKSPACE</p>
          <h1>Candidate Search</h1>
          <p className="subtitle">
            Search candidates and review credentials shared with your organization.
          </p>
        </div>
      </div>

      <div className="panel credentials-panel">
        <h2>Shared Candidate Credentials</h2>
        <p>Search by candidate name or candidate ID.</p>

        <div className="table-tools">
          <input
            placeholder="⌕ Search candidates..."
            value={employerSearch}
            onChange={(e) => setEmployerSearch(e.target.value)}
          />
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>CANDIDATE</th>
                <th>CANDIDATE ID</th>
                <th>DOCUMENT</th>
                <th>ISSUED BY</th>
                <th>SHARED ON</th>
                <th>STATUS</th>
              </tr>
            </thead>
            <tbody>
              {employerCandidates
                .filter((candidate) =>
                  `${candidate.name} ${candidate.id}`
                    .toLowerCase()
                    .includes(employerSearch.toLowerCase())
                )
                .map((candidate) => (
                  <tr key={candidate.id}>
                    <td><strong>{candidate.name}</strong></td>
                    <td>{candidate.id}</td>
                    <td>{candidate.document}</td>
                    <td>{candidate.institution}</td>
                    <td>{candidate.sharedOn}</td>
                    <td>
                      <span className={
                        candidate.status === "Verified"
                          ? "status verified"
                          : "status pending"
                      }>
                        {candidate.status}
                      </span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>

          {employerCandidates.filter((candidate) =>
            `${candidate.name} ${candidate.id}`
              .toLowerCase()
              .includes(employerSearch.toLowerCase())
          ).length === 0 && (
            <p className="empty">No matching candidates found.</p>
          )}
        </div>
      </div>
    </div>
  ) : (
    <div className="institution-dashboard">
      <div className="welcome-row">
        <div>
          <p className="eyebrow">EMPLOYER WORKSPACE</p>
          <h1>Employer Dashboard</h1>
          <p className="subtitle">
            Review candidate credentials shared with your organization.
          </p>
        </div>
      </div>

      <div className="security-banner">
        <div className="security-icon">✦</div>
        <div>
          <strong>Candidate Verification Portal</strong>
          <p>Review shared credentials and their verification status.</p>
        </div>
        <span className="secure-label">● ACTIVE</span>
      </div>

      <div className="section-heading">
        <div>
          <h2>Candidate Overview</h2>
          <p>Summary of shared candidate credentials.</p>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-top">
            <span>Total Candidates</span>
            <span className="stat-icon blue">▤</span>
          </div>
          <h2>{employerCandidates.length.toString().padStart(2, "0")}</h2>
          <small>Shared with your organization</small>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Verified</span>
            <span className="stat-icon green">✓</span>
          </div>
          <h2>
            {employerCandidates.filter((c) => c.status === "Verified").length
              .toString().padStart(2, "0")}
          </h2>
          <small>Verified credentials</small>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Pending</span>
            <span className="stat-icon orange">◷</span>
          </div>
          <h2>
            {employerCandidates.filter((c) => c.status === "Pending").length
              .toString().padStart(2, "0")}
          </h2>
          <small>Awaiting verification</small>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Institutions</span>
            <span className="stat-icon purple">◇</span>
          </div>
          <h2>
            {new Set(employerCandidates.map((c) => c.institution)).size
              .toString().padStart(2, "0")}
          </h2>
          <small>Issuing organizations</small>
        </div>
      </div>

      <div className="panel credentials-panel">
        <div className="panel-heading">
          <div>
            <h2>Recent Candidate Credentials</h2>
            <p>Recently shared documents and their status.</p>
          </div>
          <button
            className="text-btn"
            onClick={() => setActive("Candidate Search")}
          >
            View all →
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>CANDIDATE</th>
                <th>DOCUMENT</th>
                <th>ISSUED BY</th>
                <th>STATUS</th>
              </tr>
            </thead>
            <tbody>
              {employerCandidates.map((candidate) => (
                <tr key={candidate.id}>
                  <td>
                    <strong>{candidate.name}</strong>
                    <small>{candidate.id}</small>
                  </td>
                  <td>{candidate.document}</td>
                  <td>{candidate.institution}</td>
                  <td>
                    <span className={
                      candidate.status === "Verified"
                        ? "status verified"
                        : "status pending"
                    }>
                      {candidate.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
) : role === "Institution" && active !== "Settings" ? (
  active === "Verification Queue" ? (
    <div className="credentials-full-page">
      <div className="welcome-row">
        <div>
          <p className="eyebrow">INSTITUTION WORKSPACE</p>
          <h1>Verification Queue</h1>
          <p className="subtitle">
            Review and manage incoming student credential requests.
          </p>
        </div>
      </div>

      <div className="panel credentials-panel">
        <h2>Credential Review Requests</h2>
        <p>Review the submitted documents below.</p>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>REQUEST ID</th>
                <th>STUDENT</th>
                <th>DOCUMENT</th>
                <th>SUBMITTED</th>
                <th>STATUS</th>
                <th>ACTION</th>
              </tr>
            </thead>
            <tbody>
              {institutionRequests.map((request) => (
                <tr key={request.id}>
                  <td>{request.id}</td>
                  <td>{request.student}</td>
                  <td>{request.document}</td>
                  <td>{request.submitted}</td>
                  <td>
                    <span className={
                      request.status === "Approved"
                        ? "status verified"
                        : request.status === "Rejected"
                        ? "status pending"
                        : "status pending"
                    }>
                      {request.status}
                    </span>
                  </td>
                  <td>
                    {request.status === "Pending" ? (
                      <>
                        <button
                          className="text-btn"
                          onClick={() =>
                            setInstitutionRequests((current) =>
                              current.map((item) =>
                                item.id === request.id
                                  ? { ...item, status: "Approved" }
                                  : item
                              )
                            )
                          }
                        >
                          Approve
                        </button>
                        <button
                          className="text-btn"
                          onClick={() =>
                            setInstitutionRequests((current) =>
                              current.map((item) =>
                                item.id === request.id
                                  ? { ...item, status: "Rejected" }
                                  : item
                              )
                            )
                          }
                        >
                          Reject
                        </button>
                      </>
                    ) : (
                      "Completed"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  ) : (
    <div className="institution-dashboard">
      <div className="welcome-row">
        <div>
          <p className="eyebrow">INSTITUTION WORKSPACE</p>
          <h1>Institution Dashboard</h1>
          <p className="subtitle">
            Manage student credentials and review verification requests.
          </p>
        </div>
      </div>

      <div className="security-banner">
        <div className="security-icon">✦</div>
        <div>
          <strong>Institution Verification Portal</strong>
          <p>Review credential requests and manage verification activity.</p>
        </div>
        <span className="secure-label">● ACTIVE</span>
      </div>

      <div className="section-heading">
        <div>
          <h2>Verification Overview</h2>
          <p>Summary of incoming credential requests.</p>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-top">
            <span>Total Requests</span>
            <span className="stat-icon blue">▤</span>
          </div>
          <h2>{institutionRequests.length.toString().padStart(2, "0")}</h2>
          <small>All submitted requests</small>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Pending Review</span>
            <span className="stat-icon orange">◷</span>
          </div>
          <h2>
            {institutionRequests.filter((r) => r.status === "Pending").length
              .toString().padStart(2, "0")}
          </h2>
          <small>Awaiting institution review</small>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Approved</span>
            <span className="stat-icon green">✓</span>
          </div>
          <h2>
            {institutionRequests.filter((r) => r.status === "Approved").length
              .toString().padStart(2, "0")}
          </h2>
          <small>Approved requests</small>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Rejected</span>
            <span className="stat-icon purple">×</span>
          </div>
          <h2>
            {institutionRequests.filter((r) => r.status === "Rejected").length
              .toString().padStart(2, "0")}
          </h2>
          <small>Rejected requests</small>
        </div>
      </div>

      <div className="panel credentials-panel">
        <div className="panel-heading">
          <div>
            <h2>Recent Verification Requests</h2>
            <p>Review the latest student submissions.</p>
          </div>
          <button
            className="text-btn"
            onClick={() => setActive("Verification Queue")}
          >
            View all →
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>STUDENT</th>
                <th>DOCUMENT</th>
                <th>SUBMITTED</th>
                <th>STATUS</th>
              </tr>
            </thead>
            <tbody>
              {institutionRequests.map((request) => (
                <tr key={request.id}>
                  <td>{request.student}</td>
                  <td>{request.document}</td>
                  <td>{request.submitted}</td>
                  <td>
                    <span className={
                      request.status === "Approved"
                        ? "status verified"
                        : "status pending"
                    }>
                      {request.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
) : active === "Verify Document" ? (
  <div className="verify-page">
    <div className="verify-heading">
      <p className="eyebrow">CREDENTIAL AUTHENTICATION</p>
      <h1>Verify Your Document</h1>
      <p className="subtitle">
        Submit your credentials for secure verification.
      </p>
    </div>

    <div className="verify-layout">
      <div className="panel verify-upload-panel">
        <div className="verify-upload-icon">✓</div>
        <h2>Upload your document</h2>
        <p>
          Select the certificate or document you want to verify.
        </p>

        <label className="verify-dropzone">
          <span className="upload-symbol">⇧</span>
          <strong>
            {selectedFile ? selectedFile.name : "Choose a document"}
          </strong>
          <small>PDF, PNG or JPG · Maximum 10 MB</small>

          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg"
            onChange={(e) => {
              const file = e.target.files[0];
              setVerificationMessage("");
              setVerificationResult(null);
              if (!file) {
                setSelectedFile(null);
                return;
              }

              if (file.size > 10 * 1024 * 1024) {
                setSelectedFile(null);
                setVerificationMessage("File size must be below 10 MB.");
                e.target.value = "";
                return;
              }

              setSelectedFile(file);
            }}
          />
        </label>

        {selectedFile && (
          <div className="selected-file">
            <span>▤</span>
            <div>
              <strong>{selectedFile.name}</strong>
              <small>{(selectedFile.size / 1024 / 1024).toFixed(2)} MB</small>
            </div>
            <button onClick={() => {
  setSelectedFile(null);
  setVerificationResult(null);
  setVerificationMessage("");
}}>Remove</button>
          </div>
        )}

        <button
          className="primary-btn verify-submit-btn"
          disabled={!selectedFile}
          onClick={() => {
            setVerificationResult({
              status: "Pending",
              message: "Document submitted successfully. Verification is awaiting issuer confirmation.",
              reference: "VER-2026-001"
            });
            setVerificationMessage("");
            
          }}
        >
          Submit for Verification →
        </button>

        {verificationMessage && (
          <p className="verification-message">{verificationMessage}</p>
        )}
        {verificationResult && (
  <div className="verification-result">
    <h3>Submission Result</h3>

    <p>
      Status: <strong>{verificationResult.status}</strong>
    </p>

    <p>{verificationResult.message}</p>

    <p>
      Reference ID: <strong>{verificationResult.reference}</strong>
    </p>
  </div>
)}

        <p className="upload-note">
          <span>🔒</span> Your document is handled securely.
        </p>
      </div>

      <div className="verify-side-column">
        <div className="panel requirements-panel">
          <h2>Document Requirements</h2>
          <p>Before uploading, make sure your document:</p>
          <ul>
            <li>Is clear and readable.</li>
            <li>Contains the complete document.</li>
            <li>Has not been modified or edited.</li>
            <li>Is in PDF, PNG or JPG format.</li>
          </ul>
        </div>

        <div className="panel verification-steps">
          <h2>Verification Process</h2>

          <div className="verify-step">
            <span>01</span>
            <div>
              <strong>Document Submission</strong>
              <small>Upload your credential.</small>
            </div>
          </div>

          <div className="verify-step">
            <span>02</span>
            <div>
              <strong>Document Analysis</strong>
              <small>Document checks are performed.</small>
            </div>
          </div>

          <div className="verify-step">
            <span>03</span>
            <div>
              <strong>Issuer Verification</strong>
              <small>Credential details are confirmed.</small>
            </div>
          </div>

          <div className="verify-step">
            <span>04</span>
            <div>
              <strong>Verification Result</strong>
              <small>View the final verification status.</small>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
) : active === "My Credentials" ? (
  <div className="credentials-full-page">
    <div className="welcome-row">
      <div>
        <p className="eyebrow">STUDENT WORKSPACE</p>
        <h1>My Credentials</h1>
        <p className="subtitle">
          View, manage and track all your digital credentials.
        </p>
      </div>
      <button className="primary-btn" onClick={() => setShowUpload(true)}>
        + Upload Credential
      </button>
    </div>

    <div className="security-banner">
      <div className="security-icon">✦</div>
      <div>
        <strong>Your credentials, all in one place</strong>
        <p>Track document status and manage your submitted records.</p>
      </div>
      <span className="secure-label">● SECURE</span>
    </div>

    <div className="panel credentials-panel">
      <div className="panel-heading">
        <div>
          <h2>All Credentials</h2>
          <p>{credentials.length} documents in your account</p>
        </div>
      </div>

      <div className="table-tools">
        <input
          placeholder="⌕ Search credentials..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="filter-btn"
        >
          <option value="All">All Status</option>
          <option value="Verified">Verified</option>
          <option value="Pending">Pending</option>
        </select>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>DOCUMENT</th>
              <th>TYPE</th>
              <th>ISSUED BY</th>
              <th>DATE ADDED</th>
              <th>STATUS</th>
            </tr>
          </thead>
          <tbody>
            {credentials
              .filter((item) =>
                item.name.toLowerCase().includes(search.toLowerCase())
              )
              .filter((item) =>
                statusFilter === "All" || item.status === statusFilter
              )
              .map((item) => (
                <tr key={item.id}>
                  <td>
                    <strong>{item.name}</strong>
                    <small>{item.id}</small>
                  </td>
                  <td>{item.type}</td>
                  <td>{item.issuer}</td>
                  <td>{item.date}</td>
                  <td>
                    <span className={
                      item.status === "Verified"
                        ? "status verified"
                        : "status pending"
                    }>
                      ● {item.status}
                    </span>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
    </div>
  </div>
) : active === "Share & Privacy" ? (
  <div className="privacy-page">
    <div className="welcome-row">
      <div>
        <p className="eyebrow">STUDENT WORKSPACE</p>
        <h1>Share & Privacy</h1>
        <p className="subtitle">
          Control how your digital credentials are shared and accessed.
        </p>
      </div>
    </div>

    <div className="security-banner">
      <div className="security-icon">✦</div>
      <div>
        <strong>Your identity is protected</strong>
        <p>You control what information you share and with whom.</p>
      </div>
      <span className="secure-label">● SECURE</span>
    </div>

    <div className="section-heading">
      <div>
        <h2>Privacy & Consent Management</h2>
        <p>Manage access permissions for your credentials.</p>
      </div>
    </div>

    <div className="content-grid">
      <div className="panel">
        <h3>Active Sharing Permissions</h3>
        <p>Manage who can access your credentials.</p>
        {permissions.map((item) => (
  <div className="activity-item" key={item.id}>
    <div>
      <strong>{item.name}</strong>
      <small>{item.document} · Access granted</small>
    </div>

    <div className="permission-actions">
      <span className="status verified">Active</span>
      <input
      className="expiry-input"
  type="date"
  value={item.expiresOn}
  min={new Date().toISOString().split("T")[0]}
  onChange={(e) =>
    setPermissions((current) =>
      current.map((permission) =>
        permission.id === item.id
          ? { ...permission, expiresOn: e.target.value }
          : permission
      )
    )
  }
/>

      <button
        className="revoke-btn"
        onClick={() =>
          setPermissions((current) =>
            current.filter((permission) => permission.id !== item.id)
          )
        }
      >
        Revoke
      </button>
    </div>
  </div>
))}

      </div>

      <div className="panel">
        <h3>Privacy Controls</h3>
        <p>Your sharing preferences</p>

      <div className="activity-item sharing-section">
  <div>
    <strong>Selective Information Sharing</strong>
    <small>Choose which credential details you want to share.</small>
  </div>

  <div className="sharing-options">
    {["Name", "Degree", "Institution", "Graduation Year", "Grade"].map((field) => (
      <label key={field} className="sharing-option">
        <input
          type="checkbox"
          checked={sharedFields.includes(field)}
          onChange={() =>
            setSharedFields((current) =>
              current.includes(field)
                ? current.filter((item) => item !== field)
                : [...current, field]
            )
          }
        />
        {field}
      </label>
    ))}
  </div>

  <p className="sharing-count">
    {sharedFields.length} details selected for sharing
  </p>
</div>

        <div className="activity-item">
          <div>
            <strong>Access Expiry</strong>
            <small>Set a time limit for shared access.</small>
          </div>
        </div>

        <div className="activity-item">
          <div>
            <strong>Revoke Access</strong>
            <small>Withdraw previously granted permissions.</small>
          </div>
        </div>
      </div>
    </div>
  </div>
) : active === "Verification History" ? (
  <div className="privacy-page">
    <div className="welcome-row">
      <div>
        <p className="eyebrow">STUDENT WORKSPACE</p>
        <h1>Verification History</h1>
        <p className="subtitle">
          Track the verification status of your digital credentials.
        </p>
      </div>
    </div>

    <div className="security-banner">
      <div className="security-icon">✦</div>
      <div>
        <strong>Your verification records</strong>
        <p>Review your credential verification history and status.</p>
      </div>
      <span className="secure-label">● SECURE</span>
    </div>

    <div className="panel">
      <h3>Verification Records</h3>
      <p>Details of your submitted credentials.</p>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>DOCUMENT</th>
              <th>TYPE</th>
              <th>ISSUED BY</th>
              <th>DATE</th>
              <th>STATUS</th>
            </tr>
          </thead>
          <tbody>
            {credentials.map((item) => (
              <tr key={item.id}>
                <td>
                  <strong>{item.name}</strong>
                  <small>{item.id}</small>
                </td>
                <td>{item.type}</td>
                <td>{item.issuer}</td>
                <td>{item.date}</td>
                <td>
                  <span
                    className={
                      item.status === "Verified"
                        ? "status verified"
                        : "status pending"
                    }
                  >
                    {item.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  </div>
  
) : active === "Settings" ? (
  <div className="credentials-full-page">
    <div className="welcome-row">
      <div>
        <p className="eyebrow">ACCOUNT MANAGEMENT</p>
        <h1>Profile & Settings</h1>
        <p className="subtitle">
          Manage your personal information and account preferences.
        </p>
      </div>
    </div>

    <div className="panel credentials-panel settings-panel">
      <h2>Personal Information</h2>
      <p>Update your profile details.</p>

     <div className="settings-form">
  <label>
    Full Name
    <input
      type="text"
      value={profileName}
      onChange={(e) => setProfileName(e.target.value)}
      placeholder="Enter full name"
    />
  </label>

  <label>
    Email Address
    <input
      type="email"
      value={profileEmail}
      onChange={(e) => setProfileEmail(e.target.value)}
      placeholder="Enter email address"
    />
  </label>

  <label>
    Phone Number
    <input
      type="tel"
      value={profilePhone}
      onChange={(e) => setProfilePhone(e.target.value)}
      placeholder="Enter phone number"
    />
  </label>

  <label>
    Account Type
    <input type="text" value={role} readOnly />
  </label>
</div>

      <button
        className="primary-btn"
       onClick={() => {
  if (!profileName.trim()) {
    alert("Please enter your full name.");
    return;
  }

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profileEmail)) {
    alert("Please enter a valid email address.");
    return;
  }

  if (profilePhone && !/^[0-9+\-\s()]{7,15}$/.test(profilePhone)) {
    alert("Please enter a valid phone number.");
    return;
  }

  alert("Profile saved successfully! (Demo only)");
}}
      >
        Save Changes
      </button>
    </div>

    <div className="panel credentials-panel settings-panel">
      <h2>Notification Preferences</h2>
      <p>Choose which updates you want to receive.</p>

      <label className="settings-toggle">
        <input type="checkbox" defaultChecked />
        Verification status updates
      </label>

      <label className="settings-toggle">
        <input type="checkbox" defaultChecked />
        Credential sharing alerts
      </label>

      <label className="settings-toggle">
        <input type="checkbox" defaultChecked />
        Account and security notifications
      </label>
    </div>

    <div className="panel credentials-panel settings-panel">
      <h2>Security</h2>
      <p>Manage your account security.</p>

      <div className="activity-item">
        <div>
          <strong>Password</strong>
          <small>Keep your account password secure.</small>
        </div>
        <span className="status verified">Protected</span>
      </div>

      <div className="activity-item">
        <div>
          <strong>Two-Factor Authentication</strong>
          <small>Additional account protection.</small>
        </div>
        <span className="status pending">Not configured</span>
      </div>
    </div>
  </div>
) : (
  <>

          <div className="welcome-row">
            <div>
              <p className="eyebrow">STUDENT WORKSPACE</p>
              <h1>{active === "Overview" ? `Good morning, ${profileName}` : active}</h1>
              <p className="subtitle">Manage your digital credentials with confidence and security.</p>
            </div>
            <button className="primary-btn" onClick={() => setShowUpload(true)}>
              + Upload Credential
            </button>
          </div>

          <div className="security-banner">
            <div className="security-icon">✦</div>
            <div>
              <strong>Your identity is protected</strong>
              <p>Your credential information is securely managed. You control what you share and with whom.</p>
            </div>
            <span className="secure-label">● SECURE</span>
          </div>

          <div className="section-heading">
            <div>
              <h2>Credential Overview</h2>
              <p>Here's a summary of your digital credentials.</p>
            </div>
            <span className="updated">Last updated: Today</span>
          </div>

          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-top"><span>Total Credentials</span><span className="stat-icon blue">▤</span></div>
              <h2>04</h2>
              <small>Across all categories</small>
            </div>
            <div className="stat-card">
              <div className="stat-top"><span>Verified</span><span className="stat-icon green">✓</span></div>
              <h2>03</h2>
              <small className="green-text">75% successfully verified</small>
            </div>
            <div className="stat-card">
              <div className="stat-top"><span>Pending Review</span><span className="stat-icon orange">◷</span></div>
              <h2>01</h2>
              <small>Awaiting issuer confirmation</small>
            </div>
            <div className="stat-card">
              <div className="stat-top"><span>Active Shares</span><span className="stat-icon purple">◇</span></div>
              <h2>02</h2>
              <small>Controlled access permissions</small>
            </div>
          </div>

          <div className="content-grid">
            <div className="panel credentials-panel">
              <div className="panel-heading">
                <div>
                  <h2>My Credentials</h2>
                  <p>View and manage your uploaded documents.</p>
                </div>
                <button className="text-btn" onClick={() => setActive("My Credentials")}>View all →</button>
              </div>

              <div className="table-tools">
                <input
                  placeholder="⌕  Search credentials..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
                <button className="filter-btn">☷ Filter</button>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>DOCUMENT</th>
                      <th>TYPE</th>
                      <th>ISSUED BY</th>
                      <th>STATUS</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map((item) => (
                      <tr key={item.id}>
                        <td>
                          <strong>{item.name}</strong>
                          <small>{item.id}</small>
                        </td>
                        <td>{item.type}</td>
                        <td>{item.issuer}</td>
                        <td>
                          <span className={item.status === "Verified" ? "status verified" : "status pending"}>
                            ● {item.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {filtered.length === 0 && <p className="empty">No matching credentials found.</p>}
              </div>
            </div>

            <div className="right-column">
              <div className="panel activity-panel">
                <div className="panel-heading">
                  <div><h2>Recent Activity</h2><p>Your latest updates</p></div>
                </div>
                <div className="activity-item">
                  <span className="activity-dot green-bg">✓</span>
                  <div><strong>Degree certificate verified</strong><small>Today · 10:30 AM</small></div>
                </div>
                <div className="activity-item">
                  <span className="activity-dot blue-bg">↗</span>
                  <div><strong>Credential shared</strong><small>Yesterday · 04:15 PM</small></div>
                </div>
                <div className="activity-item">
                  <span className="activity-dot orange-bg">◷</span>
                  <div><strong>Internship certificate submitted</strong><small>Yesterday · 11:20 AM</small></div>
                </div>
                <button className="text-btn activity-link" onClick={() => setActive("Verification History")}>View activity history →</button>
              </div>

              <div className="privacy-card">
                <div className="privacy-icon">◇</div>
                <h3>Your data. Your control.</h3>
                <p>Choose exactly which information you share with institutions and employers.</p>
                <button onClick={() => setActive("Share & Privacy")}>Manage Privacy →</button>
              </div>
            </div>
          </div>

          <footer className="main-footer">
            <span>© 2026 CredShield AI. All rights reserved.</span>
            <span>Privacy Policy　 ·　 Terms of Service　 ·　 Help Center</span>
          </footer>
        </>
      )}
      
      </section>
    </main>

      {showUpload && (
        <div className="modal-backdrop" onClick={() => setShowUpload(false)}>
          <div className="upload-modal" onClick={(e) => e.stopPropagation()}>
            <button className="close-btn" onClick={() => setShowUpload(false)}>×</button>
            <h2>Upload Credential</h2>
            <p>Select a document to begin the credential submission process.</p>
            <label className="upload-area">
              <span>⇧</span>
              <strong>Choose a document</strong>
              <small>PDF, PNG or JPG formats</small>
              <input type="file" accept=".pdf,.png,.jpg,.jpeg" />
            </label>
            <button className="primary-btn full-btn" onClick={() => setShowUpload(false)}>Close</button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
