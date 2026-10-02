-- ============================================================================
-- DB CREATION & SCHEMA DESIGN FOR MS SQL SERVER
-- ============================================================================
IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'Licensing Health Literacy')
BEGIN
    CREATE DATABASE [Licensing Health Literacy];
END
GO

USE [Licensing Health Literacy];
GO

-- Clean up existing tables if re-running script (Order matters due to Foreign Keys)
IF OBJECT_ID('dbo.licences', 'U') IS NOT NULL DROP TABLE dbo.licences;
IF OBJECT_ID('dbo.licence_agreements', 'U') IS NOT NULL DROP TABLE dbo.licence_agreements;
IF OBJECT_ID('dbo.licence_types', 'U') IS NOT NULL DROP TABLE dbo.licence_types;
IF OBJECT_ID('dbo.licence_holders', 'U') IS NOT NULL DROP TABLE dbo.licence_holders;
IF OBJECT_ID('dbo.System_Users', 'U') IS NOT NULL DROP TABLE dbo.System_Users;
GO

-- 1. Table: System_Users (For system admins, owners, and auditors)
CREATE TABLE System_Users (
    user_id INT IDENTITY(1,1) PRIMARY KEY,
    first_name NVARCHAR(50) NOT NULL,
    last_name NVARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    role VARCHAR(20) DEFAULT 'Owner' CHECK (role IN ('Admin', 'Owner', 'Auditor')),
    created_at DATETIME DEFAULT GETDATE()
);

-- 2. Table: Licence_Holders (Searchable database requirement)
CREATE TABLE licence_holders (
    holder_id INT IDENTITY(1,1) PRIMARY KEY,
    first_name NVARCHAR(50) NOT NULL,
    last_name NVARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20) NULL,
    organization NVARCHAR(100) DEFAULT N'La Trobe University',
    preferred_language VARCHAR(10) DEFAULT 'en', -- Supports translation feature
    is_active BIT DEFAULT 1,                     -- Soft-delete flag for legal compliance
    created_at DATETIME DEFAULT GETDATE()
);

-- 3. Table: Licence_Types (Catalog of available IP/Tool licences)
CREATE TABLE licence_types (
    licence_type_id INT IDENTITY(1,1) PRIMARY KEY,
    title NVARCHAR(150) NOT NULL,
    description NVARCHAR(MAX) NULL,
    fee DECIMAL(10, 2) DEFAULT 0.00,
    validity_duration_months INT DEFAULT 12
);

-- 4. Table: Licence_Agreements (Tracks legal office plain-language agreements)
CREATE TABLE licence_agreements (
    agreement_id INT IDENTITY(1,1) PRIMARY KEY,
    version VARCHAR(20) NOT NULL,
    terms_text NVARCHAR(MAX) NOT NULL,
    approved_by_legal BIT DEFAULT 0,
    effective_date DATE NOT NULL
);

-- 5. Table: Licences (Main transactional entity connecting holders, agreements, and system users)
CREATE TABLE licences (
    licence_id INT IDENTITY(1,1) PRIMARY KEY,
    licence_number VARCHAR(50) UNIQUE NOT NULL,
    holder_id INT NOT NULL,
    licence_type_id INT NOT NULL,
    agreement_id INT NOT NULL,
    issued_by INT NULL,                          -- Foreign Key linking to System_Users
    issue_date DATE NOT NULL,
    expiry_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'Pending' CHECK (status IN ('Active', 'Pending', 'Expired', 'Revoked')),
    agreed_to_terms BIT DEFAULT 0,
    agreed_at DATETIME NULL,
    
    -- Foreign Keys
    CONSTRAINT fk_licence_holder FOREIGN KEY (holder_id) 
        REFERENCES licence_holders(holder_id),
    CONSTRAINT fk_licence_type FOREIGN KEY (licence_type_id) 
        REFERENCES licence_types(licence_type_id),
    CONSTRAINT fk_licence_agreement FOREIGN KEY (agreement_id) 
        REFERENCES licence_agreements(agreement_id),
    CONSTRAINT fk_licence_issued_by FOREIGN KEY (issued_by) 
        REFERENCES System_Users(user_id)
);
GO

-- ============================================================================
-- INSERT SAMPLE DATA
-- ============================================================================
-- Insert Users
INSERT INTO System_Users (first_name, last_name, email, role) VALUES
(N'Sarah', N'Connor', 's.connor@latrobe.edu.au', 'Admin'),
(N'David', N'Miller', 'd.miller@latrobe.edu.au', 'Owner');

-- Insert Licence Holders
INSERT INTO licence_holders (first_name, last_name, email, phone, organization, preferred_language) VALUES
(N'Jane', N'Doe', 'j.doe@example.com', '+61412345678', N'La Trobe Research Hub', 'en'),
(N'Wei', N'Zhang', 'w.zhang@example.com', '+61423456789', N'Monash Innovation Lab', 'zh'),
(N'Carlos', N'Silva', 'c.silva@example.com', '+61434567890', N'BioHealth Ltd', 'es');

-- Insert Licence Types
INSERT INTO licence_types (title, description, fee, validity_duration_months) VALUES
(N'QuestionPro IP Assessment Tool', N'Standard licence for accessing La Trobe IP questionnaires', 0.00, 12),
(N'Research Data Analytics Suite', N'Advanced analytics package for research projects', 250.00, 24);

-- Insert Legal Agreements
INSERT INTO licence_agreements (version, terms_text, approved_by_legal, effective_date) VALUES
('v1.0-PlainLang', N'By holding this licence, you acknowledge compliance with La Trobe IP policy...', 1, '2026-01-01');

-- Insert Licences (Assigned to System_Users 1 and 2)
INSERT INTO licences (licence_number, holder_id, licence_type_id, agreement_id, issued_by, issue_date, expiry_date, status, agreed_to_terms, agreed_at) VALUES
('LIC-LTU-2026-001', 1, 1, 1, 1, '2026-02-01', '2027-02-01', 'Active', 1, '2026-02-01 09:30:00'),
('LIC-LTU-2026-002', 2, 1, 1, 2, '2026-03-15', '2027-03-15', 'Active', 1, '2026-03-15 11:15:00'),
('LIC-LTU-2026-003', 3, 2, 1, 1, '2026-04-01', '2028-04-01', 'Pending', 0, NULL);
GO

-- ============================================================================
-- VERIFICATION & CRUD TESTS
-- ============================================================================

-- CREATE
INSERT INTO licence_holders (first_name, last_name, email, phone, organization) 
VALUES (N'Alex', N'Smith', 'a.smith@latrobe.edu.au', '+61445566778', N'La Trobe Dept of CS');

-- READ (Search Active Licences with Holder and Admin Issuer Details)
SELECT 
    l.licence_number,
    CONCAT(h.first_name, ' ', h.last_name) AS holder_name,
    h.email AS holder_email,
    lt.title AS licence_type,
    CONCAT(u.first_name, ' ', u.last_name) AS issued_by_admin,
    l.status,
    l.expiry_date
FROM licences l
INNER JOIN licence_holders h ON l.holder_id = h.holder_id
INNER JOIN licence_types lt ON l.licence_type_id = lt.licence_type_id
LEFT JOIN System_Users u ON l.issued_by = u.user_id
WHERE l.status = 'Active';

-- UPDATE: Contact Info
UPDATE licence_holders 
SET phone = '+61499998888' 
WHERE holder_id = 1;

-- UPDATE: Activate Pending Licence
UPDATE licences 
SET status = 'Active', 
    agreed_to_terms = 1, 
    agreed_at = GETDATE() 
WHERE licence_id = 3;

-- DELETE: Remove a specific cancelled/pending record safely
DELETE FROM licences 
WHERE licence_id = 3 AND status = 'Pending';
GO


USE [Licensing Health Literacy];
GO

-- Index for quick lookup on licence numbers
CREATE NONCLUSTERED INDEX IX_licences_licence_number 
ON licences(licence_number);

-- Index for searching licence holders by email or active status
CREATE NONCLUSTERED INDEX IX_licence_holders_email_active 
ON licence_holders(email, is_active);
GO


ALTER TABLE licences 
ADD CONSTRAINT DF_licences_issue_date DEFAULT GETDATE() FOR issue_date;


ALTER TABLE licences 
ADD CONSTRAINT chk_expiry_after_issue CHECK (expiry_date >= issue_date);