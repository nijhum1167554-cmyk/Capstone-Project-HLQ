-- PAMUDI: Sprint 4 migration — extends the schema in "SQLQuery2.sql sprint 3.sql"
-- so every field on the apply.html form has somewhere to live. Safe to re-run:
-- every ALTER is guarded with an existence check, and the Languages seed only
-- inserts rows that don't already exist.
--
-- Run this AFTER "SQLQuery2.sql sprint 3.sql" (or against an existing
-- HLQ_Database that already has the Sprint 3 tables).

USE HLQ_Database;
GO

-- ============================================================
-- 1. New columns on Applications
-- ============================================================

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'OrganisationDepartment')
    ALTER TABLE Applications ADD OrganisationDepartment NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ABN')
    ALTER TABLE Applications ADD ABN NVARCHAR(50) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'Website')
    ALTER TABLE Applications ADD Website NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'StudyOutline')
    ALTER TABLE Applications ADD StudyOutline NVARCHAR(MAX) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'TypeOfStudyOther')
    ALTER TABLE Applications ADD TypeOfStudyOther NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'SettingOther')
    ALTER TABLE Applications ADD SettingOther NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'HealthCondition')
    ALTER TABLE Applications ADD HealthCondition NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'LanguageToTranslate')
    ALTER TABLE Applications ADD LanguageToTranslate NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'WillingCommunityContact')
    ALTER TABLE Applications ADD WillingCommunityContact BIT NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'WillingResearchContact')
    ALTER TABLE Applications ADD WillingResearchContact BIT NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ChiefInvestigatorName')
    ALTER TABLE Applications ADD ChiefInvestigatorName NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ChiefInvestigatorPosition')
    ALTER TABLE Applications ADD ChiefInvestigatorPosition NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ChiefInvestigatorDepartment')
    ALTER TABLE Applications ADD ChiefInvestigatorDepartment NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ChiefInvestigatorInstitution')
    ALTER TABLE Applications ADD ChiefInvestigatorInstitution NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ChiefInvestigatorEmail')
    ALTER TABLE Applications ADD ChiefInvestigatorEmail NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'ChiefInvestigatorCountry')
    ALTER TABLE Applications ADD ChiefInvestigatorCountry NVARCHAR(100) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'StudentProjectType')
    ALTER TABLE Applications ADD StudentProjectType NVARCHAR(50) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'StudentName')
    ALTER TABLE Applications ADD StudentName NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'StudentEmail')
    ALTER TABLE Applications ADD StudentEmail NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'StudentDepartment')
    ALTER TABLE Applications ADD StudentDepartment NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'StudentOrganisationCountry')
    ALTER TABLE Applications ADD StudentOrganisationCountry NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'AuthorisedOfficerDepartment')
    ALTER TABLE Applications ADD AuthorisedOfficerDepartment NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'AuthorisedOfficerInstitution')
    ALTER TABLE Applications ADD AuthorisedOfficerInstitution NVARCHAR(255) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'AuthorisedOfficerCountry')
    ALTER TABLE Applications ADD AuthorisedOfficerCountry NVARCHAR(100) NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'AuthorisedOfficerPhone')
    ALTER TABLE Applications ADD AuthorisedOfficerPhone NVARCHAR(50) NULL;
GO

-- ============================================================
-- 2. Other investigators (repeatable section 4 of apply.html)
-- ============================================================

IF OBJECT_ID('dbo.ApplicationInvestigators', 'U') IS NULL
BEGIN
    CREATE TABLE ApplicationInvestigators (
        InvestigatorID INT IDENTITY(1,1) PRIMARY KEY,
        ApplicationID INT NOT NULL FOREIGN KEY REFERENCES Applications(ApplicationID) ON DELETE CASCADE,
        FullName NVARCHAR(255) NULL,
        Position NVARCHAR(255) NULL,
        Email NVARCHAR(255) NULL,
        Department NVARCHAR(255) NULL,
        OrganisationCountry NVARCHAR(255) NULL
    );
END
GO

-- ============================================================
-- 3. Editable-by-admin audit fields (who last edited a record, and when)
-- ============================================================

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'LastEditedByUserID')
    ALTER TABLE Applications ADD LastEditedByUserID INT NULL;

IF NOT EXISTS (SELECT 1 FROM sys.columns WHERE object_id = OBJECT_ID('Applications') AND name = 'LastEditedAt')
    ALTER TABLE Applications ADD LastEditedAt DATETIME NULL;
GO

-- ============================================================
-- 4. Seed the full apply.html language list (only inserts names
--    that aren't already present, so it's safe to re-run)
-- ============================================================

DECLARE @Languages TABLE (LanguageCode VARCHAR(10), LanguageName NVARCHAR(100));
INSERT INTO @Languages (LanguageCode, LanguageName) VALUES
    ('ar',        'Arabic'),
    ('ar-ma',     'Arabic (Morocco)'),
    ('az',        'Azerbaijani'),
    ('id',        'Bahasa (Indonesia)'),
    ('bm',        'Bambara (Mali)'),
    ('zh-cn',     'Chinese (Simplified)'),
    ('zh-tw',     'Chinese (Traditional)'),
    ('cs',        'Czech'),
    ('da',        'Danish'),
    ('nl',        'Dutch'),
    ('fil',       'Filipino'),
    ('fr-ca',     'French (Canada)'),
    ('fr-fr',     'French (France)'),
    ('de',        'German'),
    ('el',        'Greek'),
    ('hi',        'Hindi'),
    ('it',        'Italian'),
    ('ar-juba',   'Juba Arabic'),
    ('ko',        'Korean'),
    ('ms',        'Malaysian'),
    ('ne',        'Nepali'),
    ('no',        'Norwegian'),
    ('pl',        'Polish'),
    ('pt-br',     'Portuguese (Brazil)'),
    ('pt-pt',     'Portuguese (Portugal)'),
    ('ro',        'Romanian'),
    ('sr',        'Serbian'),
    ('sk',        'Slovak'),
    ('so',        'Somali'),
    ('es-ar',     'Spanish (Argentina)'),
    ('es-es',     'Spanish (Spain)'),
    ('sv',        'Swedish'),
    ('tw',        'Twi (Ghana)'),
    ('tr-au',     'Turkish (Australia)'),
    ('uk',        'Ukraine'),
    ('ur-au',     'Urdu (Australia)'),
    ('vi',        'Vietnamese'),
    ('war',       'Waray (Philippines)'),
    ('yo',        'Yoruba (Nigeria)'),
    ('en-parent', 'Adaptation for Parents (English)'),
    ('no-parent', 'Adaptation for Parents (Norwegian)'),
    ('ru-parent', 'Adaptation for Parents (Russian)');

INSERT INTO Languages (LanguageCode, LanguageName)
SELECT src.LanguageCode, src.LanguageName
FROM @Languages src
WHERE NOT EXISTS (
    SELECT 1 FROM Languages existing
    WHERE existing.LanguageName = src.LanguageName
);
GO
