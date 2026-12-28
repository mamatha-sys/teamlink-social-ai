-- Keys for outside services, typed into the Connections page. They belong to this installation,
-- not to one organisation, and are encrypted with TOKEN_KEY before they are stored.
CREATE TABLE service_connections (
  service text PRIMARY KEY,
  sealed text NOT NULL,
  updated_by uuid REFERENCES users(id) ON DELETE SET NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);

GRANT SELECT, INSERT, UPDATE, DELETE ON service_connections TO teamlink_app;
GRANT SELECT ON service_connections TO teamlink_publisher;

-- Only the owner of the organisation that was set up first may change them.
CREATE FUNCTION installation_org() RETURNS uuid
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS
  'SELECT id FROM organizations ORDER BY created_at, id LIMIT 1';
REVOKE ALL ON FUNCTION installation_org() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION installation_org() TO teamlink_app;
