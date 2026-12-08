# Features and screenshots


<table>
  <tr>
    <td width="50%" valign="top">
      <h4>🎓 For students</h4>
      <ul>
        <li>Browse events as cards with posters, places-left bars and <i>Full</i> / <i>Almost full</i> badges</li>
        <li>Search by keyword, filter by date or "only events with places left"</li>
        <li>Register and cancel in one click – capacity-safe across many servers</li>
        <li>Ticket-style <b>QR codes</b>, plus <b>Add to calendar</b> (<code>.ics</code>)</li>
        <li>"Tomorrow", "Starts in 3 days" labels and a past-events archive</li>
        <li><b>Campus map</b>: each event page pins its building, and <code>/map</code> lists what's on in every building</li>
        <li><b>Organiser card</b> with email, phone and social links (checked: <code>https://</code> on the right site only)</li>
        <li><b>Share</b> button (phone share sheet, or Copy link / WhatsApp / Telegram / Email) and rich <b>link previews</b> with the poster</li>
        <li>❤️ <b>Interested</b> button with counts, and a <i>Most popular</i> sort</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h4>🛠️ For admins</h4>
      <ul>
        <li>Create and edit events with poster upload (checked to be a real image)</li>
        <li><b>Dashboard</b>: registrations, check-ins, likes and fill rate per event</li>
        <li>Attendee lists with <b>CSV export</b> through a 5-minute link</li>
        <li><b>QR check-in</b> at the door – forged, cancelled and repeat tickets rejected</li>
      </ul>
      <h4>☁️ For the cloud</h4>
      <ul>
        <li>Every page shows which server and zone answered – load balancing you can see</li>
        <li><code>/health</code> for the load balancer, one log line per request</li>
        <li>QR tickets made in the background through a queue</li>
      </ul>
    </td>
  </tr>
</table>

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="screenshots/event-detail.png" alt="Event detail page with poster, places-left bar and registration status"></td>
    <td width="50%"><img src="screenshots/tickets.png" alt="My registrations: ticket cards with QR codes"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Event page</b> – poster, places left, one-click register and Add to calendar</sub></td>
    <td align="center"><sub><b>My registrations</b> – every ticket carries a signed QR code</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="screenshots/dashboard.png" alt="Admin dashboard with fill-rate bars"></td>
    <td width="50%"><img src="screenshots/checkin.png" alt="QR check-in page showing a successful check-in"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Admin dashboard</b> – how every upcoming event is filling up</sub></td>
    <td align="center"><sub><b>Check-in</b> – scan or paste a ticket at the door</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="screenshots/attendees.png" alt="Attendee list with summary cards and CSV export"></td>
    <td width="50%"><img src="screenshots/event-form.png" alt="Create event form with poster preview"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Attendees</b> – summary cards and CSV export</sub></td>
    <td align="center"><sub><b>New event</b> – the poster previews before upload</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="50%" valign="top"><img src="screenshots/campus-map.png" alt="Campus map with the Computing Centre highlighted and upcoming-event counts on each building"></td>
    <td width="50%" valign="top"><img src="screenshots/organiser-share.png" alt="Event page with the Interested count, Share button and organiser card with social links"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Campus map</b> – what's on in every building, drawn from one JSON file</sub></td>
    <td align="center"><sub><b>Organiser card, share and likes</b> – contact details only for logged-in students</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="screenshots/popular.png" alt="Events sorted by Most popular, each card showing a heart with its Interested count"></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><sub><b>Most popular</b> – every card carries an Interested heart and count</sub></td>
  </tr>
</table>

<p align="center">
  <img src="screenshots/mobile.png" alt="The app on a phone: home page, menu and tickets" width="85%"><br>
  <sub>Fully responsive: the same app on a phone</sub>
</p>

---

[← Back to the README](../README.md) · [All docs](README.md)
