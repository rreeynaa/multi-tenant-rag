package rag.authz

default allow := false

roles := {r | some r in input.user.roles}
is_admin if "admin" in roles

allow if {
	input.action == "query"
	count(roles & {"viewer", "editor", "admin"}) > 0
}

allow if {
	input.action == "upload"
	count(roles & {"editor", "admin"}) > 0
	input.resource.level <= input.user.clearance
	department_ok
}

allow if {
	input.action in {"audit", "revoke"}
	is_admin
}

department_ok if is_admin
department_ok if input.resource.department in {input.user.department, "general"}

# null means every department within the user's own tenant
departments := null if is_admin
departments := [input.user.department, "general"] if not is_admin

decision := {
	"allow": allow,
	"filter": {"tenant": input.user.tenant, "max_level": input.user.clearance, "departments": departments},
}
