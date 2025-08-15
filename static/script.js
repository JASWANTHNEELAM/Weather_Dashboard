document.addEventListener("DOMContentLoaded", function() {
  const body = document.body;
  let bgUrl = body.getAttribute("data-bg");
  if (!bgUrl) bgUrl = "{{ url_for('static', filename='bg/default.png') }}";
  body.style.backgroundImage = `url('${bgUrl}')`;
  body.style.backgroundSize = "cover";
  body.style.backgroundPosition = "center";
  body.style.backgroundRepeat = "no-repeat";
  body.style.backgroundAttachment = "fixed";
});
