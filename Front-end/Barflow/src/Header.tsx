import { useState, useEffect } from "react";
import logo from "./assets/logo2.png";
import lockIcon from "./assets/lock.svg";
import "./Header.css";

type HeaderProps = {
  page?: string
  isConnected: boolean
  username: string
  onDisconnect: () => void
}

// this function formats the date to a string in the format of "Day · Time"
// so basically its a clock that shows the current day and time in the header

function formatNow(date: Date) {
  const day = date.toLocaleDateString("en-EN", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
  const time = date.toLocaleTimeString("en-EN", {
    hour: "2-digit",
    minute: "2-digit",
  });
  return `${day.charAt(0).toUpperCase() + day.slice(1)} · ${time}`;
}

// this is the header component

export default function Header({

// the page default page is login if the user is not connected, otherwise it will be the current page
// the isConnected prop is a boolean that determines if the user is connected or not
// the username prop is the name of the connected user that shows up visually nex to the disconnect button
// the onDisconnect prop is a function that will be called when the user clicks on the disconnect button

  page = "Login",
  isConnected,
  username,
  onDisconnect,
}: HeaderProps) {
  // this const is the current date and time
  const [now, setNow] = useState(new Date());
// this useEffect hook updates the current date and time every 30 seconds
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000 * 30);
    return () => clearInterval(id);
  }, []);

  return (
    // this is the left part of the header that contains logo, brand name and the current page
    <header className="header">
      <div className="header__left">
        <img className="header__logo" src={logo} alt="logo" />
        <span className="header__brand">BARFLOW</span>
        <span className="header__sep">/</span>
        <span className="header__page">{page}</span>
      </div>
{/* this is the right part of the header that contains the date and user information */}
      <div className="header__right">
        <span className="header__date">{formatNow(now)}</span>
        {/* if the user is connected the page will the username and the disconnect button */}
        {/* else it will show a lock icon and the text "locked" */}
        {isConnected ? (
          <>
            <span className="header__username">{username}</span>
            <button className="header__disconnect" type="button" onClick={onDisconnect}>
              Disconnect
            </button>
          </>
        ) : (
          <span className="header__access">
            <img src={lockIcon} alt="" width={14} height={14} />
            locked
          </span>
        )}
      </div>
    </header>
  );
}