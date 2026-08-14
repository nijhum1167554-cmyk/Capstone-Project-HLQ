-- ============================================================================
-- HLQ Licensing Database System - Master Database Schema (MS SQL Server)
-- ============================================================================

USE master;
GO

IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'HLQ_Database')
BEGIN
    CREATE DATABASE HLQ_Database;
END
GO

USE HLQ_Database;
GO

-- ----------------------------------------------------------------------------
-- 1. Drop Tables if They Exist (For Clean Environment Setup)
-- ----------------------------------------------------------------------------
IF OBJECT_ID('dbo.ApplicationLanguages', 'U') IS NOT NULL DROP TABLE dbo.ApplicationLanguages;
IF OBJECT_ID('dbo.ElectronicSignatures', 'U') IS NOT NULL DROP TABLE dbo.ElectronicSignatures;
IF OBJECT_ID('dbo.Licences', 'U') IS NOT NULL DROP TABLE dbo.Licences;
IF OBJECT_ID('dbo.Questionnaires', 'U') IS NOT NULL DROP TABLE dbo.Questionnaires;
IF OBJECT_ID('dbo.Applications', 'U') IS NOT NULL DROP TABLE dbo.Applications;
IF OBJECT_ID('dbo.Languages', 'U') IS NOT NULL DROP TABLE dbo.Languages;
IF OBJECT_ID('dbo.Users', 'U') IS NOT NULL DROP TABLE dbo.Users;
GO

-- ----------------------------------------------------------------------------
-- 2. Users Table
-- ----------------------------------------------------------------------------
CREATE TABLE Users (
    UserID INT IDENTITY(1,1) PRIMARY KEY,
    Email NVARCHAR(255) NOT NULL UNIQUE,
    PasswordHash NVARCHAR(255) NOT NULL,
    Role NVARCHAR(50) NOT NULL DEFAULT 'User',
    CreatedAt DATETIME2 DEFAULT GETDATE()
);
GO

-- ----------------------------------------------------------------------------
-- 3. Languages Master Table
-- ----------------------------------------------------------------------------
CREATE TABLE Languages (
    LanguageID INT IDENTITY(1,1) PRIMARY KEY,
    LanguageName NVARCHAR(100) NOT NULL UNIQUE,
    IsAdaptation BIT DEFAULT 0
);
GO

-- ----------------------------------------------------------------------------
-- 4. Applications Table
-- ----------------------------------------------------------------------------
CREATE TABLE Applications (
    ApplicationID INT IDENTITY(1,1) PRIMARY KEY,
    UserID INT NOT NULL,
    
    -- Organisation Details
    Organisation NVARCHAR(255) NOT NULL,
    Department NVARCHAR(255),
    ABN NVARCHAR(50),
    Address NVARCHAR(MAX),
    Postcode NVARCHAR(20),
    CountryOfOrganisation NVARCHAR(100),
    Website NVARCHAR(255),
    LMIC_Status_Org NVARCHAR(50),
    WHO_Region_Org NVARCHAR(50),
    
    -- Contact & Authorised Officer Details
    ContactName NVARCHAR(255) NOT NULL,
    ContactEmail NVARCHAR(255) NOT NULL,
    ContactPosition NVARCHAR(255),
    ChiefInvestigator NVARCHAR(255),
    OtherInvestigators NVARCHAR(MAX),
    IsStudentProject BIT DEFAULT 0,
    StudentDetails NVARCHAR(MAX),
    
    -- Project Details
    ProjectName NVARCHAR(255) NOT NULL,
    StudyOutline NVARCHAR(MAX),
    TypeOfStudy NVARCHAR(100),
    Setting NVARCHAR(100),
    HealthCondition NVARCHAR(255),
    DemographicGroup NVARCHAR(255),
    GeographicalLocation NVARCHAR(255),
    CountryOfStudy NVARCHAR(100),
    LMIC_Status_Study NVARCHAR(50),
    WHO_Region_Study NVARCHAR(50),
    
    -- Participant Metrics & Dates
    StartDate DATE,
    EndDate DATE,
    TimePoint1 INT DEFAULT 0,
    TimePoint2 INT DEFAULT 0,
    TimePoint3 INT DEFAULT 0,
    TotalParticipants INT DEFAULT 0,
    
    -- Admin & Tracking Status
    ApplicationStatus NVARCHAR(50) DEFAULT 'Pending',
    FeeExclGST DECIMAL(10,2) DEFAULT 0.00,
    InvoiceSent BIT DEFAULT 0,
    AgreementSent BIT DEFAULT 0,
    AgreementReturned BIT DEFAULT 0,
    UserPackageSent BIT DEFAULT 0,
    
    CreatedAt DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT FK_Applications_Users FOREIGN KEY (UserID) 
        REFERENCES Users(UserID) ON DELETE CASCADE
);
GO

-- ----------------------------------------------------------------------------
-- 5. Questionnaires Table
-- ----------------------------------------------------------------------------
CREATE TABLE Questionnaires (
    QuestionnaireID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NOT NULL,
    WhichScales NVARCHAR(255) NOT NULL,
    TranslationRequired BIT DEFAULT 0,
    LanguageToTranslate NVARCHAR(100),
    CONSTRAINT FK_Questionnaires_Applications FOREIGN KEY (ApplicationID) 
        REFERENCES Applications(ApplicationID) ON DELETE CASCADE
);
GO

-- ----------------------------------------------------------------------------
-- 6. ApplicationLanguages Junction Table
-- ----------------------------------------------------------------------------
CREATE TABLE ApplicationLanguages (
    ApplicationID INT NOT NULL,
    LanguageID INT NOT NULL,
    PRIMARY KEY (ApplicationID, LanguageID),
    CONSTRAINT FK_AppLang_Applications FOREIGN KEY (ApplicationID) 
        REFERENCES Applications(ApplicationID) ON DELETE CASCADE,
    CONSTRAINT FK_AppLang_Languages FOREIGN KEY (LanguageID) 
        REFERENCES Languages(LanguageID) ON DELETE CASCADE
);
GO

-- ----------------------------------------------------------------------------
-- 7. Licences Table
-- ----------------------------------------------------------------------------
CREATE TABLE Licences (
    LicenceID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NOT NULL UNIQUE,
    LicenceNumber NVARCHAR(50) NOT NULL UNIQUE,
    LicenceStatus NVARCHAR(50) DEFAULT 'Pending',
    IssuedDate DATE,
    ExpiryDate DATE,
    CONSTRAINT FK_Licences_Applications FOREIGN KEY (ApplicationID) 
        REFERENCES Applications(ApplicationID) ON DELETE CASCADE
);
GO

-- ----------------------------------------------------------------------------
-- 8. Electronic Signatures Table
-- ----------------------------------------------------------------------------
CREATE TABLE ElectronicSignatures (
    SignatureID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NOT NULL UNIQUE,
    SignerName NVARCHAR(255) NOT NULL,
    SignerEmail NVARCHAR(255) NOT NULL,
    SignerRole NVARCHAR(100),
    SignatureData NVARCHAR(MAX) NOT NULL,
    SignedAt DATETIME2 DEFAULT GETDATE(),
    CONSTRAINT FK_Signatures_Applications FOREIGN KEY (ApplicationID) 
        REFERENCES Applications(ApplicationID) ON DELETE CASCADE
);
GO

-- ----------------------------------------------------------------------------
-- 9. Search Performance Indexes
-- ----------------------------------------------------------------------------
CREATE INDEX idx_app_status ON Applications(ApplicationStatus);
CREATE INDEX idx_app_org ON Applications(Organisation);
CREATE INDEX idx_app_country ON Applications(CountryOfStudy);
CREATE INDEX idx_app_contact ON Applications(ContactEmail);
CREATE INDEX idx_licence_number ON Licences(LicenceNumber);
GO

-- ----------------------------------------------------------------------------
-- 10. Initial Data Seeding
-- ----------------------------------------------------------------------------
INSERT INTO Languages (LanguageName, IsAdaptation) VALUES 
('English', 0),
('Arabic', 0),
('Chinese (Simplified)', 0),
('Chinese (Traditional)', 0),
('French (Canada)', 0),
('German', 0),
('Hindi', 0),
('Spanish (Spain)', 0),
('Adaptation for Parents (English)', 1);

INSERT INTO Users (Email, PasswordHash, Role) 
VALUES ('natasha.vanantwerpen@adelaide.edu.au', 'scrypt:hashedpasswordexample', 'User');

INSERT INTO Applications (
    UserID, Organisation, Address, Postcode, CountryOfOrganisation, 
    ContactName, ContactEmail, ChiefInvestigator, OtherInvestigators, 
    ProjectName, TypeOfStudy, Setting, CountryOfStudy, StartDate, EndDate, 
    TotalParticipants, ApplicationStatus
) 
VALUES (
    1, 'The University of Adelaide', 'North Terrace, Adelaide, SA 5005', '5005', 'Australia',
    'Joe Bloggs', 'natasha.vanantwerpen@adelaide.edu.au', 'Sam Smith', 'Vicky Fields, Andy Morrow',
    'The impact of health interventions', 'Longitudinal survey', 'Community', 'Australia', 
    '2024-05-01', '2024-07-15', 260, 'Approved'
);

INSERT INTO Licences (ApplicationID, LicenceNumber, LicenceStatus, IssuedDate)
VALUES (1, 'L24039', 'Active', '2024-05-02');

INSERT INTO Questionnaires (ApplicationID, WhichScales, TranslationRequired)
VALUES (1, 'All nine scales', 0);

INSERT INTO ApplicationLanguages (ApplicationID, LanguageID)
VALUES (1, 1);

INSERT INTO ElectronicSignatures (ApplicationID, SignerName, SignerEmail, SignerRole, SignatureData)
VALUES (1, 'Joe Bloggs', 'joe.bloggs@adelaide.edu.au', 'Authorised Officer', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==');
GO