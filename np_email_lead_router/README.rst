CRM Email Lead Router
=====================

Configure CRM email aliases that create leads with a selected sales team, salesperson, lead/opportunity type, and tags. The addon uses Odoo's native email alias gateway and its default lead values.

Features
========

* Create a CRM email alias tied to an alias domain.
* Assign incoming leads to a CRM team and optional salesperson.
* Apply lead/opportunity type and CRM tags as alias defaults.
* Restrict senders to everyone, known contacts, or followers using Odoo's alias security options.
* Archive a route to stop accepting new email through its alias while preserving the configuration.
* Company-scoped route access and configuration.

Configuration
=============

#. Install CRM and configure at least one incoming mail path and alias domain in Odoo.
#. Assign the ``CRM Email Route Manager`` group to CRM managers who maintain routing rules.
#. Open CRM → Email Lead Routes and create a route with an unused alias name and the correct alias domain.
#. Select the target sales team, optional salesperson, lead type, and tags. Choose the sender policy appropriate for the mailbox.
#. Forward the corresponding mailbox to the displayed alias address. The alias becomes active when the route is saved.

Odoo must already be able to receive inbound email through its mail gateway. This addon does not configure DNS, MX records, IMAP/POP servers, or mail forwarding. Incoming messages to the alias create CRM leads; replies to existing leads continue to use Odoo's standard message threading.

Development notes
=================

The module follows OCA-style naming and separation of models, views, security, and documentation. It uses Odoo's native ``mail.alias`` model instead of implementing a parallel email gateway. It is independently authored and is not an OCA-maintained addon.
