-- Review-only private schema design. No apply, no Data API grants.
begin;
create schema contractops;
revoke all on schema contractops from public, anon, authenticated, service_role;
create table contractops.contract (
 tenant_id uuid not null,
 contract_id text not null,
 metadata_epoch bigint not null check(metadata_epoch>0),
 primary key(tenant_id,contract_id)
);
create table contractops.document_version (
 tenant_id uuid not null,
 contract_id text not null,
 document_id text not null,
 version_id text not null,
 source_sha256 text not null check(source_sha256 ~ '^[0-9a-f]{64}$'),
 source_text text not null check(octet_length(source_text)<=262144),
 valid_from date not null,
 valid_to date,
 known_from timestamptz not null,
 known_to timestamptz,
 execution_status text not null check(execution_status in ('executed','draft','withdrawn')),
 parent_document_id text,
 parent_version_id text,
 check(valid_to is null or valid_to>valid_from),
 check(known_to is null or known_to>known_from),
 check((parent_document_id is null)=(parent_version_id is null)),
 primary key(tenant_id,contract_id,document_id,version_id),
 foreign key(tenant_id,contract_id) references contractops.contract(tenant_id,contract_id),
 foreign key(tenant_id,contract_id,parent_document_id,parent_version_id)
 references contractops.document_version(tenant_id,contract_id,document_id,version_id)
);
create index doc_temporal on contractops.document_version(tenant_id,contract_id,valid_from,known_from);
create table contractops.doc_access (
 tenant_id uuid not null, contract_id text not null, document_id text not null,version_id text not null,
 principal_id uuid not null, acl_epoch bigint not null check(acl_epoch>0),
 primary key(tenant_id,contract_id,document_id,version_id,principal_id),
 foreign key(tenant_id,contract_id,document_id,version_id) references contractops.document_version(tenant_id,contract_id,document_id,version_id)
);
alter table contractops.contract enable row level security;
alter table contractops.contract force row level security;
alter table contractops.document_version enable row level security;
alter table contractops.document_version force row level security;
alter table contractops.doc_access enable row level security;
alter table contractops.doc_access force row level security;
revoke all on all tables in schema contractops from public, anon, authenticated, service_role;
-- Before any staging apply: trusted membership and full-document completeness,
-- document-version nonoverlap validation, source-byte/hash check, transaction
-- scope ACL before rank plus epoch check at delivery, object storage lifecycle,
-- least privilege server role, audit/retention, RLS negative tests.
commit;
